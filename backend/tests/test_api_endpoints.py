"""Integration tests for SIGHA API logic using direct DB session injection.
Ultra-fast, deterministic, and idempotent with clean fixture.
"""
import pytest
from app.db.database import SessionLocal, Base, engine
from app.db.seed import seed_database
from app.api.routes import (
    get_escuelas, get_asignaturas, get_conflictos,
    get_kpis, ejecutar_caso_demostrativo, generar_asignaturas_nivel,
    GenerarNivelRequest
)


@pytest.fixture(autouse=True)
def clean_db():
    """Resetea la base de datos a su estado inicial de semilla antes de cada prueba."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_database()
    yield


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_escuelas_incluye_5_s1_con_civil_focal(db):
    escuelas = get_escuelas(db)
    assert len(escuelas) == 5
    focal = next((e for e in escuelas if e.es_focal is True), None)
    assert focal is not None
    assert "Ingeniería Civil" in focal.nombre


def test_catalogo_59_asignaturas_plan_antiguo(db):
    asignaturas = get_asignaturas(nivel=None, db=db)
    assert len(asignaturas) == 59
    assert asignaturas[0]["codigo"] == "23011"
    assert asignaturas[0]["nombre"] == "Cálculo Diferencial"
    assert asignaturas[-1]["codigo"] == "25123"
    assert asignaturas[-1]["nombre"] == "Electivo Especialidad IV"


def test_conflictos_detecta_h02_y_h05(db):
    conflictos = get_conflictos(db)
    codigos = [c["regla_codigo"] for c in conflictos]
    assert "H02" in codigos
    assert "H05" in codigos


def test_caso_demostrativo_resuelve_h02_y_publica_v2(db):
    res = ejecutar_caso_demostrativo(db)
    assert res["status"] == "completado"
    assert res["version_aprobada"] == 2

    # Verificar que el conflicto H02 ya no existe en la grilla
    nuevos_conf = get_conflictos(db)
    codigos = [c["regla_codigo"] for c in nuevos_conf]
    assert "H02" not in codigos


def test_generar_nivel_automatico_10_nivel(db):
    req = GenerarNivelRequest(periodo_id=1, nivel=10)
    res = generar_asignaturas_nivel(req, db)
    assert res["status"] == "ok"
    assert len(res["asignaturas_programadas"]) == 6


def test_kpis_estructura_y_valores(db):
    data = get_kpis(db)
    assert "antecedentes_diagnostico" in data
    assert "kpis_operativos" in data
    assert data["antecedentes_diagnostico"]["K1_choques_percibidos"]["valor"] == 62.1
    assert data["antecedentes_diagnostico"]["K2_cambios_percibidos"]["valor"] == 55.2
    assert "K3" in data["kpis_operativos"]
    assert "K6" in data["kpis_operativos"]
