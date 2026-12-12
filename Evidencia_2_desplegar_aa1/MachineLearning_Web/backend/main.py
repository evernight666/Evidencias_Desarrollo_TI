from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import pandas as pd

from backend.modelos.regresion import analizar_regresion
from backend.modelos.clasificacion import analizar_clasificacion
from backend.modelos.clustering import analizar_clustering

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "datasets"
FRONTEND = ROOT.parent / "frontend"

app = FastAPI(title="Plataforma de Machine Learning", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/estado")
def estado():
    return {"estado": "activo", "mensaje": "API de Machine Learning funcionando"}

@app.get("/api/regresion")
def regresion():
    try:
        return analizar_regresion(DATA / "dataset1_regresion.csv")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/clasificacion")
def clasificacion():
    try:
        return analizar_clasificacion(DATA / "dataset2_clasificacion.csv")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/clustering")
def clustering():
    try:
        return analizar_clustering(DATA / "dataset3_clustering.csv")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
