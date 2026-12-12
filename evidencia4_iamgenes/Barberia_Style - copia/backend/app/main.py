
import os
from pathlib import Path
from datetime import datetime
import io
import json

import requests
import numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from PIL import Image, UnidentifiedImageError

from backend.app.chatbot import responder_chat


# ========================================
# CONFIGURACIÓN
# ========================================

BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"

load_dotenv(BASE_DIR / "backend" / ".env")

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL")

# Resultados del analizador asociados a cada cliente
perfiles_cabello = {}

app = FastAPI(
    title="Barbería Style",
    description="Chatbot y gestión de solicitudes de citas",
    version="1.0"
)


# ========================================
# MODELOS DE DATOS
# ========================================

class MensajeChat(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    mensaje: str = Field(min_length=1, max_length=2000)


class SolicitudCita(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    servicio: str
    fecha: str
    hora: str
    session_id: str | None = None
    estilo_corte: str | None = None

# ========================================
# ENVÍO A N8N
# ========================================

def enviar_cita_n8n(datos_cita):

    if not N8N_WEBHOOK_URL:
        raise HTTPException(
            status_code=500,
            detail="No está configurada la URL de n8n."
        )

    try:
        respuesta = requests.post(
            N8N_WEBHOOK_URL,
            json=datos_cita,
            timeout=20
        )

        respuesta.raise_for_status()
        return True

    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail=f"No se pudo enviar la solicitud a n8n: {str(error)}"
        )


# ========================================
# ESTADO DE LA API
# ========================================

@app.get("/api/estado")
def estado():
    return {
        "estado": "activo",
        "negocio": "Barbería Style"
    }


# ========================================
# CHATBOT
# ========================================

@app.post("/api/chat")
def chat(datos: MensajeChat):

    try:
        # Recuperar el perfil de cabello del cliente
        perfil = perfiles_cabello.get(datos.session_id)

        # Enviar el mensaje y el perfil a Groq
        resultado = responder_chat(
            datos.session_id,
            datos.mensaje,
            perfil_cabello=perfil
        )

        # Comprobar si el chatbot recopiló una cita
        cita = resultado.get("cita")

        if cita:

            # Convertir DD/MM/AAAA a AAAA-MM-DD
            try:
                fecha = datetime.strptime(
                    cita["fecha"],
                    "%d/%m/%Y"
                ).strftime("%Y-%m-%d")

            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail="La fecha de la cita no es válida."
                )

            # Recuperar perfil del cliente
            perfil = perfiles_cabello.get(datos.session_id, {})

            datos_cita = {
                "nombre": cita["nombre"],
                "servicio": cita["servicio"],
                "fecha": fecha,
                "hora": cita["hora"],
                "tipo_cabello": perfil.get(
                    "nombre_categoria",
                    "No analizado"
                ),
                "confianza_cabello": perfil.get(
                    "confianza",
                    0
                )
            }

            enviar_cita_n8n(datos_cita)

            resultado["respuesta"] = (
                "¡Tu solicitud de cita fue enviada correctamente! "
                "El negocio se comunicará contigo para confirmar "
                "la disponibilidad."
            )

        return {
            "respuesta": resultado["respuesta"]
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Error al procesar el mensaje: {str(error)}"
        )


# ========================================
# FORMULARIO DE CITAS
# ========================================

@app.post("/api/citas")
def registrar_cita(datos: SolicitudCita):

    # Excluir session_id del envío a n8n
    datos_cita = datos.model_dump(
        exclude={"session_id"}
    )

    # Recuperar el perfil de cabello del cliente
    perfil = (
        perfiles_cabello.get(datos.session_id, {})
        if datos.session_id
        else {}
    )

    # Agregar información del análisis
    datos_cita["tipo_cabello"] = perfil.get(
        "nombre_categoria",
        "No analizado"
    )

    datos_cita["confianza_cabello"] = perfil.get(
        "confianza",
        0
    )

    enviar_cita_n8n(datos_cita)

    return {
        "estado": "enviado",
        "mensaje": "La solicitud de cita fue enviada al negocio.",
        "cita": datos_cita
    }


# ========================================
# CLASIFICADOR DE TIPO DE CABELLO (IA)
# ========================================

MODEL_DIR = BASE_DIR / "modelos" / "cabello"
MODEL_PATH = MODEL_DIR / "clasificador.keras"
CLASSES_PATH = MODEL_DIR / "clases.json"

_modelo_cabello = None
_clases_cabello = None

NOMBRES_CLASES_CABELLO = {
    "braids": "Trenzas",
    "curly": "Rizado",
    "dreadlocks": "Rastas",
    "kinky": "Afro / muy rizado",
    "short_men": "Cabello corto masculino",
    "straight": "Lacio",
    "wavy": "Ondulado"
}


def cargar_modelo_cabello():
    """Carga el modelo una sola vez."""

    global _modelo_cabello, _clases_cabello

    if _modelo_cabello is None:

        if not MODEL_PATH.exists() or not CLASSES_PATH.exists():
            raise HTTPException(
                status_code=503,
                detail="No se encontraron los archivos del modelo de cabello."
            )

        try:
            import tensorflow as tf

            _modelo_cabello = tf.keras.models.load_model(
                MODEL_PATH
            )

            with open(
                CLASSES_PATH,
                "r",
                encoding="utf-8"
            ) as archivo:
                _clases_cabello = json.load(archivo)

        except Exception as error:
            _modelo_cabello = None
            _clases_cabello = None

            raise HTTPException(
                status_code=503,
                detail=f"No se pudo cargar el modelo de cabello: {str(error)}"
            )

    return _modelo_cabello, _clases_cabello


# ========================================
# ESTADO DEL CLASIFICADOR
# ========================================

@app.get("/api/clasificador/cabello/estado")
def estado_clasificador_cabello():

    return {
        "disponible": MODEL_PATH.exists() and CLASSES_PATH.exists(),
        "categorias": list(NOMBRES_CLASES_CABELLO.values())
    }


# ========================================
# ANALIZAR TIPO DE CABELLO
# ========================================

@app.post("/api/clasificar/cabello")
async def clasificar_cabello(
    imagen: UploadFile = File(...),
    session_id: str = Form(...)
):
    """Recibe una fotografía y devuelve la categoría de cabello estimada."""

    tipos_permitidos = {
        "image/jpeg",
        "image/png",
        "image/webp"
    }

    if imagen.content_type not in tipos_permitidos:
        raise HTTPException(
            status_code=415,
            detail="Formato no permitido. Sube una imagen JPG, PNG o WEBP."
        )

    if not session_id.strip() or len(session_id) > 100:
        raise HTTPException(
            status_code=400,
            detail="El identificador de sesión no es válido."
        )

    contenido = await imagen.read()

    if not contenido:
        raise HTTPException(
            status_code=400,
            detail="El archivo está vacío."
        )

    if len(contenido) > 8 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="La imagen supera el límite de 8 MB."
        )

    try:
        foto = Image.open(
            io.BytesIO(contenido)
        ).convert("RGB")

        foto = foto.resize((224, 224))

        arreglo = np.asarray(
            foto,
            dtype=np.float32
        )

        lote = np.expand_dims(
            arreglo,
            axis=0
        )

    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(
            status_code=400,
            detail="No se pudo leer la imagen."
        )

    modelo, clases = cargar_modelo_cabello()

    try:
        predicciones = modelo.predict(
            lote,
            verbose=0
        )[0]

        indice = int(np.argmax(predicciones))
        clase = str(clases[indice])
        confianza = float(predicciones[indice]) * 100

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo analizar la imagen: {str(error)}"
        )

    # Guardar el resultado asociado al cliente
    resultado = {
        "categoria": clase,
        "nombre_categoria": NOMBRES_CLASES_CABELLO.get(
            clase,
            clase.replace("_", " ").title()
        ),
        "confianza": round(confianza, 2),
        "mensaje": (
            "Resultado orientativo: la predicción puede equivocarse "
            "según la iluminación, el ángulo y la calidad de la fotografía."
        )
    }

    perfiles_cabello[session_id] = resultado

    return resultado


# ========================================
# PUBLICAR PÁGINA WEB
# ========================================

app.mount(
    "/",
    StaticFiles(
        directory=FRONTEND_DIR,
        html=True
    ),
    name="frontend"
)
