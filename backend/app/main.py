"""FastAPI application entry point for SIGHA.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router as api_router
from app.db.database import engine, Base

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SIGHA — Sistema de Información para la Gestión de Horarios Académicos",
    description="Prototipo académico no oficial para la Escuela de Ingeniería Civil de la Universidad de La Serena (ULS).",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/")
def root():
    return {
        "sistema": "SIGHA",
        "descripcion": "Sistema de Información para la Gestión de Horarios Académicos (ULS)",
        "nota": "Prototipo académico no oficial — Datos 100% ficticios salvo planilla curricular",
        "estado": "operativo",
        "documentacion": "/docs"
    }
