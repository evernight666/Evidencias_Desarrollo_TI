
import os
from pathlib import Path
from datetime import datetime

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.app.chatbot import responder_chat

# ========================================
# CONFIGURACIÓN
# ========================================

BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"

load_dotenv(BASE_DIR / "backend" / ".env")

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL")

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
        resultado = responder_chat(
            datos.session_id,
            datos.mensaje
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

            datos_cita = {
                "nombre": cita["nombre"],
                "servicio": cita["servicio"],
                "fecha": fecha,
                "hora": cita["hora"]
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

    datos_cita = datos.model_dump()

    enviar_cita_n8n(datos_cita)

    return {
        "estado": "enviado",
        "mensaje": "La solicitud de cita fue enviada al negocio.",
        "cita": datos_cita
    }


# ========================================
# PUBLICAR PÁGINA WEB
# ========================================

app.mount(
    "/",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="frontend"
)
