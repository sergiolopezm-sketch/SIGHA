"""Pruebas de las correcciones del Informe 3: permisos por rol verificados en el servidor,
canal algedónico (escalamiento ordinario vs alerta directa a S5) y programación vigente por período.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import Base, engine
from app.db.seed import seed_database


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_database()
    yield


client = TestClient(app)


def _post(url, rol, json=None):
    return client.post(url, json=json or {}, headers={"X-Rol": rol} if rol else {})


# --- Permisos por rol -----------------------------------------------------------

ACCIONES_ADMINISTRATIVAS = [
    ("/api/solicitudes", {"escuela_id": 1, "prestador_id": 1, "asignatura_plan_id": 1,
                          "periodo_id": 1, "fecha_limite": "2026-12-31"}),
    ("/api/respuestas", {"requerimiento_id": 1, "factibilidad": "confirmado", "responsable": "x"}),
    ("/api/grilla/conciliar", {"sesion_id": 1, "nuevo_dia": "VIERNES", "motivo": "x"}),
    ("/api/grilla/generar-nivel", {"periodo_id": 1, "nivel": 10}),
    ("/api/versiones/avanzar-estado", {"propuesta_id": 1, "nuevo_estado": "en_revision", "autorizado_por": "x"}),
    ("/api/programacion/publicar", {"periodo_id": 1}),
    ("/api/algedonico/escalar", None),
    ("/api/algedonico/directo-s5", None),
    ("/api/demo/ejecutar-caso", None),
]


@pytest.mark.parametrize("url,body", ACCIONES_ADMINISTRATIVAS)
def test_estudiante_no_puede_ejecutar_acciones_administrativas(url, body):
    r = _post(url, "usuario_consulta", body)
    assert r.status_code == 403, r.text


@pytest.mark.parametrize("url,body", ACCIONES_ADMINISTRATIVAS)
def test_auditor_solo_lectura(url, body):
    assert _post(url, "auditor_s3_star", body).status_code == 403


def test_sin_rol_se_rechaza():
    assert _post("/api/demo/ejecutar-caso", None).status_code == 403


def test_estudiante_puede_consultar():
    for url in ["/api/grilla", "/api/versiones", "/api/kpi", "/api/programacion"]:
        assert client.get(url, headers={"X-Rol": "usuario_consulta"}).status_code == 200


def test_prestador_no_emite_solicitudes_pero_responde():
    body = ACCIONES_ADMINISTRATIVAS[0][1]
    assert _post("/api/solicitudes", "unidad_prestadora", body).status_code == 403
    assert _post("/api/solicitudes", "director_escuela", body).status_code == 200
    r = _post("/api/respuestas", "unidad_prestadora",
              {"requerimiento_id": 1, "factibilidad": "confirmado", "responsable": "Jefe Depto."})
    assert r.status_code == 200


def test_coordinador_no_aprueba_y_autoridad_no_envia_a_revision():
    body = {"propuesta_id": 1, "nuevo_estado": "en_revision", "autorizado_por": "x"}
    assert _post("/api/versiones/avanzar-estado", "autoridad_s3", body).status_code == 403
    assert _post("/api/versiones/avanzar-estado", "coordinador_s2", body).status_code == 200


# --- Canal algedónico ------------------------------------------------------------

def test_escalamiento_ordinario_no_omite_instancias():
    r1 = _post("/api/algedonico/escalar", "coordinador_s2").json()
    assert r1["nuevo_nivel"] == "S3" and r1["via"] == "escalamiento_ordinario"
    r2 = _post("/api/algedonico/escalar", "autoridad_s3").json()
    assert r2["nuevo_nivel"] == "S5"


def test_alerta_directa_llega_a_s5_desde_s2():
    assert client.get("/api/algedonico").json()["nivel_actual"] == "S2"
    r = _post("/api/algedonico/directo-s5", "director_escuela")
    assert r.status_code == 200
    estado = client.get("/api/algedonico").json()
    assert estado["nivel_actual"] == "S5"
    assert estado["via"] == "alerta_directa_s5"


# --- Programación vigente por período ---------------------------------------------

def test_no_se_publica_seccion_individual():
    body = {"propuesta_id": 1, "nuevo_estado": "publicado", "autorizado_por": "x"}
    r = _post("/api/versiones/avanzar-estado", "autoridad_s3", body)
    assert r.status_code == 400
    assert "período" in r.json()["detail"]


def test_publicacion_bloqueada_con_h05_abierto():
    estado = client.get("/api/programacion").json()
    assert estado["puede_publicar"] is False
    assert estado["bloqueantes_abiertos"] >= 1
    assert _post("/api/programacion/publicar", "autoridad_s3", {"periodo_id": 1}).status_code == 400


def _aprobar(prop_id):
    for estado, rol in [("en_revision", "coordinador_s2"), ("validado", "coordinador_s2"), ("aprobado", "autoridad_s3")]:
        r = _post("/api/versiones/avanzar-estado", rol,
                  {"propuesta_id": prop_id, "nuevo_estado": estado, "autorizado_por": rol,
                   "fundamento": "Sin bloqueos tras revalidar"})
        assert r.status_code == 200, r.text


def test_una_sola_programacion_vigente_por_periodo():
    # Resolver H02 (caso demo) y H05 (Taller de Liderazgo a sala con capacidad suficiente)
    assert _post("/api/demo/ejecutar-caso", "coordinador_s2").status_code == 200
    h05 = next(c for c in client.get("/api/grilla/conflictos").json() if c["regla_codigo"] == "H05")
    alt = h05["alternativas"][0]
    assert alt["tipo"] == "cambio_sala"
    r = _post("/api/grilla/conciliar", "coordinador_s2",
              {"sesion_id": h05["sesion_objetivo_id"], "nueva_sala_id": alt["sala_id"], "motivo": "H05"})
    assert r.status_code == 200
    assert not [c for c in client.get("/api/grilla/conflictos").json() if c["severidad"] == "bloqueante"]

    for v in client.get("/api/versiones").json():
        es_ultima = all(not (o["asignatura_codigo"] == v["asignatura_codigo"] and o["numero_version"] > v["numero_version"])
                        for o in client.get("/api/versiones").json())
        if es_ultima and v["estado"] != "aprobado":
            _aprobar(v["propuesta_id"])

    p1 = _post("/api/programacion/publicar", "autoridad_s3", {"periodo_id": 1})
    assert p1.status_code == 200, p1.text
    assert p1.json()["programacion"]["numero_version"] == 1
    p2 = _post("/api/programacion/publicar", "autoridad_s3", {"periodo_id": 1})
    assert p2.status_code == 400  # las secciones ya están publicadas, no aprobadas de nuevo

    estado = client.get("/api/programacion").json()
    assert estado["vigente"]["numero_version"] == 1
    assert sum(1 for h in estado["historial"] if h["vigente"]) == 1
