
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

INSTRUCCIONES = """
Eres el asistente virtual de Barbería Style.

Atiende a los clientes de manera amable, profesional y sencilla.

Servicios:
- Corte clásico: S/ 25.
- Corte Fade: S/ 35.
- Perfilado de barba: S/ 20.

Los precios son referenciales para esta demostración.

Responde siempre en español.
No inventes horarios, disponibilidad ni información.
No afirmes que una cita está confirmada.
"""

# ========================================
# FUNCIONES AUXILIARES
# ========================================

def es_afirmacion(mensaje):
    return mensaje.strip().lower() in [
        "si", "sí", "confirmo", "confirmar",
        "correcto", "de acuerdo", "está bien",
        "ok", "acepto"
    ]


def es_cancelacion(mensaje):
    return mensaje.strip().lower() in [
        "no", "cancelar", "cancelo",
        "olvidalo", "olvídalo"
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
        "cancelar", "cancela", "cancelar cita"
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

def responder_chat(session_id: str, mensaje: str):

    texto = mensaje.strip()
    texto_lower = texto.lower()

    if session_id in reservas:
        return procesar_reserva(session_id, texto)

    palabras_reserva = [
        "reservar", "reserva", "cita",
        "agendar", "agendo", "sacar cita"
    ]

    if any(palabra in texto_lower for palabra in palabras_reserva):
        return {
            "respuesta": iniciar_reserva(session_id),
            "cita": None
        }

    if session_id not in conversaciones:
        conversaciones[session_id] = []

    historial = conversaciones[session_id]

    mensajes = [
        SystemMessage(content=INSTRUCCIONES)
    ]

    mensajes.extend(historial[-10:])
    mensajes.append(HumanMessage(content=texto))

    respuesta = llm.invoke(mensajes)
    texto_respuesta = respuesta.content

    historial.append(HumanMessage(content=texto))
    historial.append(AIMessage(content=texto_respuesta))

    return {
        "respuesta": texto_respuesta,
        "cita": None
    }
