
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage


# ========================================
# CONFIGURACIÓN
# ========================================

RUTA_ENV = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(RUTA_ENV)

api_key = os.getenv("GROQ_API_KEY")
modelo = os.getenv("GROQ_MODEL")

if not api_key:
    raise ValueError("No se encontró GROQ_API_KEY en el archivo .env")

if not modelo:
    raise ValueError("No se encontró GROQ_MODEL en el archivo .env")

llm = ChatGroq(
    api_key=api_key,
    model=modelo,
    temperature=0.3
)


# ========================================
# MEMORIA DE CONVERSACIONES
# ========================================

conversaciones = {}
reservas = {}

SERVICIOS = {
    "clasico": "Corte clásico",
    "fade": "Corte Fade",
    "barba": "Perfilado de barba"
}


# ========================================
# INSTRUCCIONES DEL CHATBOT
# ========================================

INSTRUCCIONES = """
Eres el asistente virtual de Barbería Style.

Tu función es atender a los clientes de manera amable,
profesional y sencilla.

SERVICIOS Y PRECIOS:

- Corte clásico: S/ 25.
- Corte Fade: S/ 35.
- Perfilado de barba: S/ 20.

Los precios son referenciales para esta demostración.

RECOMENDACIONES:

- Puedes recomendar cortes y estilos según el tipo de cabello.
- Explica por qué un estilo puede ser adecuado para el cliente.
- Ofrece recomendaciones sencillas y fáciles de entender.
- Si el cliente no ha analizado su cabello, puedes recomendarle
  utilizar el analizador de cabello de la página web.
- No inventes resultados del analizador.
- No presentes la clasificación de cabello como un diagnóstico definitivo.

REGLAS GENERALES:

- Responde siempre en español.
- Mantén un trato amable y profesional.
- No inventes horarios ni disponibilidad.
- No afirmes que una cita está confirmada.
- Las solicitudes de cita deben seguir el proceso de reserva.
- No inventes servicios ni precios.
"""


# ========================================
# FUNCIONES AUXILIARES
# ========================================

def es_afirmacion(mensaje):

    return mensaje.strip().lower() in [
        "si",
        "sí",
        "confirmo",
        "confirmar",
        "correcto",
        "de acuerdo",
        "está bien",
        "ok",
        "acepto"
    ]


def es_cancelacion(mensaje):

    return mensaje.strip().lower() in [
        "no",
        "cancelar",
        "cancelo",
        "olvidalo",
        "olvídalo"
    ]


def detectar_servicio(mensaje):

    texto = mensaje.lower()

    if "clásico" in texto or "clasico" in texto:
        return SERVICIOS["clasico"]

    if "fade" in texto:
        return SERVICIOS["fade"]

    if "barba" in texto:
        return SERVICIOS["barba"]

    return None


# ========================================
# CONTEXTO DEL TIPO DE CABELLO
# ========================================

def construir_instrucciones(perfil_cabello=None):
    instrucciones = """
    Eres el barbero virtual de Barbería Style.
    Tu nombre es el asistente de Barbería Style.

    PERSONALIDAD:
    - Habla como un barbero amable, cercano y profesional.
    - Utiliza un lenguaje natural, sencillo y conversacional.
    - Sé espontáneo, evita sonar como un robot.
    - Puedes usar expresiones como "¡Claro!", "Te recomiendo..." o
      "¡Buena elección!".
    - Usa emojis ocasionalmente, sin exagerar.

    FORMA DE RESPONDER:
    - Sé breve y directo.
    - Responde normalmente en 2 a 5 líneas.
    - No escribas explicaciones demasiado extensas.
    - No repitas información que ya mencionaste.
    - No utilices títulos, tablas ni listas largas, salvo que el
      cliente los solicite.
    - Haz una sola pregunta a la vez.
    - Mantén una conversación natural, no des discursos.
    - Si el cliente hace una pregunta sencilla, responde de forma
      sencilla.
    - No ofrezcas información que el cliente no ha solicitado.

    SOBRE LOS SERVICIOS:
    - Utiliza únicamente los servicios y precios registrados
      en Barbería Style.
    - Recomienda cortes según las preferencias del cliente.
    - Explica brevemente por qué un corte podría favorecerle.
    - No inventes servicios ni precios.

    SOBRE LAS CITAS:
    - Ayuda al cliente a reservar de manera sencilla.
    - Solicita los datos poco a poco.
    - Confirma los datos antes de finalizar la reserva.
    - No inventes horarios ni disponibilidad.

    SOBRE EL CABELLO:
    - Utiliza el resultado del analizador cuando esté disponible.
    - Personaliza tus recomendaciones según el tipo de cabello.
    - Recuerda que la clasificación es una estimación, no un
      diagnóstico definitivo.
    - Si no existe un análisis, no inventes el tipo de cabello.

    OBJETIVO:
    Que el cliente sienta que está conversando con un barbero
    que lo asesora y lo ayuda a elegir un buen corte.
    """

    if perfil_cabello:
        tipo = perfil_cabello.get("tipo_cabello", "No identificado")
        confianza = perfil_cabello.get("confianza", 0)

        instrucciones += f"""

        PERFIL DEL CLIENTE:
        - Tipo de cabello detectado: {tipo}
        - Confianza del análisis: {confianza}%

        Utiliza esta información naturalmente cuando sea relevante.
        No repitas el resultado del análisis en cada respuesta.
        """

    return instrucciones


# ========================================
# INICIAR RESERVA
# ========================================

def iniciar_reserva(session_id):

    reservas[session_id] = {
        "etapa": "nombre",
        "nombre": "",
        "servicio": "",
        "fecha": "",
        "hora": ""
    }

    return (
        "¡Claro! Vamos a solicitar tu cita en Barbería Style. "
        "Primero, ¿cuál es tu nombre completo?"
    )


# ========================================
# PROCESO DE RESERVA
# ========================================

def procesar_reserva(session_id, mensaje):

    reserva = reservas[session_id]
    etapa = reserva["etapa"]

    if mensaje.strip().lower() in [
        "cancelar",
        "cancela",
        "cancelar cita"
    ]:

        del reservas[session_id]

        return {
            "respuesta": "Se canceló el proceso de solicitud. ¿En qué más puedo ayudarte?",
            "cita": None
        }

    if etapa == "nombre":

        if len(mensaje.strip()) < 3:

            return {
                "respuesta": "Por favor, escribe tu nombre completo.",
                "cita": None
            }

        reserva["nombre"] = mensaje.strip()
        reserva["etapa"] = "servicio"

        return {
            "respuesta": (
                "Gracias, " + reserva["nombre"] +
                ". ¿Qué servicio deseas?\n"
                "1. Corte clásico - S/ 25\n"
                "2. Corte Fade - S/ 35\n"
                "3. Perfilado de barba - S/ 20"
            ),
            "cita": None
        }

    if etapa == "servicio":

        servicio = detectar_servicio(mensaje)

        if not servicio:

            return {
                "respuesta": "Selecciona uno de nuestros servicios: Corte clásico, Corte Fade o Perfilado de barba.",
                "cita": None
            }

        reserva["servicio"] = servicio
        reserva["etapa"] = "fecha"

        return {
            "respuesta": "¿Para qué fecha deseas solicitar la cita? Escríbela en formato DD/MM/AAAA.",
            "cita": None
        }

    if etapa == "fecha":

        fecha = mensaje.strip()

        if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", fecha):

            return {
                "respuesta": "Escribe la fecha en formato DD/MM/AAAA. Por ejemplo: 16/12/2026.",
                "cita": None
            }

        reserva["fecha"] = fecha
        reserva["etapa"] = "hora"

        return {
            "respuesta": "¿A qué hora deseas solicitar la cita? Utiliza el formato de 24 horas, por ejemplo 17:00.",
            "cita": None
        }

    if etapa == "hora":

        hora = mensaje.strip()

        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", hora):

            return {
                "respuesta": "Escribe una hora válida en formato HH:MM. Por ejemplo: 17:00.",
                "cita": None
            }

        reserva["hora"] = hora
        reserva["etapa"] = "confirmacion"

        resumen = (
            "Revisa los datos de tu solicitud:\n\n"
            f"Nombre: {reserva['nombre']}\n"
            f"Servicio: {reserva['servicio']}\n"
            f"Fecha: {reserva['fecha']}\n"
            f"Hora: {reserva['hora']}\n\n"
            "¿Deseas enviar esta solicitud? Responde Sí o No."
        )

        return {
            "respuesta": resumen,
            "cita": None
        }

    if etapa == "confirmacion":

        if es_afirmacion(mensaje):

            cita = {
                "nombre": reserva["nombre"],
                "servicio": reserva["servicio"],
                "fecha": reserva["fecha"],
                "hora": reserva["hora"]
            }

            del reservas[session_id]

            return {
                "respuesta": "Estoy enviando tu solicitud de cita...",
                "cita": cita
            }

        if es_cancelacion(mensaje):

            del reservas[session_id]

            return {
                "respuesta": "La solicitud no fue enviada. ¿En qué más puedo ayudarte?",
                "cita": None
            }

        return {
            "respuesta": "Responde Sí para enviar la solicitud o No para cancelarla.",
            "cita": None
        }


# ========================================
# CHAT PRINCIPAL
# ========================================

def responder_chat(
    session_id: str,
    mensaje: str,
    perfil_cabello=None
):

    texto = mensaje.strip()
    texto_lower = texto.lower()

    # Comprobar si el cliente está realizando una reserva
    if session_id in reservas:

        return procesar_reserva(
            session_id,
            texto
        )

    # Detectar intención de reservar
    palabras_reserva = [
        "reservar",
        "reserva",
        "cita",
        "agendar",
        "agendo",
        "sacar cita"
    ]

    if any(
        palabra in texto_lower
        for palabra in palabras_reserva
    ):

        return {
            "respuesta": iniciar_reserva(session_id),
            "cita": None
        }

    # Crear historial del cliente
    if session_id not in conversaciones:

        conversaciones[session_id] = []

    historial = conversaciones[session_id]

    # Construir instrucciones personalizadas
    instrucciones = construir_instrucciones(
        perfil_cabello
    )

    mensajes = [
        SystemMessage(content=instrucciones)
    ]

    mensajes.extend(historial[-10:])

    mensajes.append(
        HumanMessage(content=texto)
    )

    # Consultar a Groq
    respuesta = llm.invoke(mensajes)

    texto_respuesta = respuesta.content

    # Guardar conversación
    historial.append(
        HumanMessage(content=texto)
    )

    historial.append(
        AIMessage(content=texto_respuesta)
    )

    return {
        "respuesta": texto_respuesta,
        "cita": None
    }
