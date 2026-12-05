"""Pruebas de aceptación PT43–PT60 de la especificación técnica de correcciones (5-dic-2026).
Cada prueba lleva el identificador del documento para mantener el mapeo prueba ↔ requisito.
"""
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.main import app
from app.db.database import Base, SessionLocal, engine
from app.db.seed import seed_database
from app.db.catalogo import leer_catalogo, conciliar, resolver_codigo, detectar_ciclos
from app.db.models import (
    AsignaturaPlan, AlertaAlgedonica, AvisoCambio, CambioHorario, PlanCurricular, ProgramacionPeriodo,
    RequerimientoDocente, RespuestaDocente, Seccion, prerrequisitos_tabla,
)
from app.kpi import formulas as F
from app import servicios


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_database()
    yield


@pytest.fixture
def db():
    s = SessionLocal()
    try:
        yield s
    finally:
        s.close()


client = TestClient(app)


def post(url, rol=None, json=None, token=None):
    h = {}
    if rol:
        h["X-Rol"] = rol
    if token:
        h["Authorization"] = f"Bearer {token}"
    return client.post(url, json=json if json is not None else {}, headers=h)


# --- PT43–PT45: catálogo e integridad -------------------------------------------------------

def test_PT43_catalogo_59_de_59_conforme_con_la_planilla(db):
    fuente = {f.codigo: f for f in leer_catalogo()}
    bd = {a.codigo: a for a in db.query(AsignaturaPlan).all()}
    assert len(fuente) == 59 and set(fuente) == set(bd)
    for cod, f in fuente.items():
        a = bd[cod]
        assert (a.nombre, a.nivel, a.horas_teoria, a.horas_lab, a.creditos) == \
               (f.nombre, f.nivel, f.horas_teoria, f.horas_lab, f.creditos), cod
        assert a.periodicidad == f.periodicidad and a.regimen == "Semestral"
        assert (a.requisito_original or "") == f.requisito_original
        assert a.requisito_nivel == f.requisito_nivel
        esperados = {resolver_codigo(lit, list(fuente))[0] for lit in f.requisitos_codigo}
        assert {p.codigo for p in a.prerrequisitos} == esperados, cod
    rep = conciliar(list(fuente.values()))
    assert (rep["anuales"], rep["con_laboratorio"], rep["con_requisito"]) == (19, 27, 53)
    assert rep["valido"] and not rep["duplicados"]
    # Casos de aceptación de la especificación
    assert (bd["23011"].horas_teoria, bd["23011"].horas_lab, bd["23011"].creditos) == (8, 0, 10)
    assert "25014" not in bd and (bd["5014"].horas_teoria, bd["5014"].creditos) == (2, 2)
    sw = bd["5081"]
    assert (sw.nivel, sw.horas_teoria, sw.horas_lab, sw.creditos, sw.periodicidad) == (8, 2, 2, 5, "Anual")
    assert [p.codigo for p in sw.prerrequisitos] == ["5071"]
    li = bd["5102"]
    assert (li.nivel, li.horas_teoria, li.horas_lab, li.creditos, li.requisito_nivel, li.periodicidad) == \
           (10, 0, 4, 5, 7, "Semestral")


def test_PT43b_ceros_iniciales_se_resuelven_por_coincidencia_unica():
    codigos = [f.codigo for f in leer_catalogo()]
    assert resolver_codigo("03041", codigos)[0] == "3041"
    assert resolver_codigo("07034", codigos)[0] == "7034"
    assert resolver_codigo("99999", codigos)[0] is None
    assert "coincidencia numérica" in " ".join(conciliar(leer_catalogo())["transformaciones"])


def _nueva_asignatura(db, **kw):
    plan = db.query(PlanCurricular).first()
    datos = dict(plan_id=plan.id, codigo="9999", nombre="Prueba", nivel=1, horas_teoria=1, horas_lab=0,
                 creditos=1, periodicidad="Semestral")
    datos.update(kw)
    db.add(AsignaturaPlan(**datos))
    db.commit()


@pytest.mark.parametrize("cambio", [
    {"codigo": "23011"},          # duplicado en el mismo plan
    {"nivel": 13},                # nivel fuera de rango
    {"horas_teoria": -1},         # horas negativas
    {"creditos": -2},             # créditos negativos
    {"periodicidad": "Trimestral"},  # dominio inválido
])
def test_PT44_integridad_rechaza_datos_invalidos(db, cambio):
    with pytest.raises(IntegrityError):
        _nueva_asignatura(db, **cambio)
    db.rollback()
    assert db.query(AsignaturaPlan).count() == 59  # transacción sin cambios


def test_PT45_prerrequisitos_validos_sin_ciclos(db):
    a = db.query(AsignaturaPlan).filter_by(codigo="23021").first()
    with pytest.raises(IntegrityError):  # prerrequisito propio
        db.execute(prerrequisitos_tabla.insert().values(asignatura_id=a.id, prerrequisito_id=a.id))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):  # referencia inexistente (FK)
        db.execute(prerrequisitos_tabla.insert().values(asignatura_id=a.id, prerrequisito_id=99999))
        db.commit()
    db.rollback()
    aristas = {x.codigo: [p.codigo for p in x.prerrequisitos] for x in db.query(AsignaturaPlan).all()}
    assert detectar_ciclos(aristas) == []
    assert detectar_ciclos({"A": ["B"], "B": ["A"]}) == ["A", "B"]
    # El requisito por nivel se conserva como condición, sin inventar equivalencias
    li = db.query(AsignaturaPlan).filter_by(codigo="5102").first()
    assert li.requisito_original == "7º Nivel" and li.requisito_nivel == 7 and li.prerrequisitos == []


def test_integridad_fisica_de_la_base(db):
    assert db.execute(text("PRAGMA integrity_check")).scalar() == "ok"
    assert db.execute(text("PRAGMA foreign_key_check")).fetchall() == []


# --- PT46–PT47: motor de reglas ---------------------------------------------------------------

def test_PT46_avance_mixto_5081_5102_H06_se_resuelve_moviendo_bloque():
    conf = client.get("/api/grilla/conflictos").json()
    h06 = next(c for c in conf if c["regla_codigo"] == "H06" and "Liderazgo" in c["sesiones_involucradas"])
    assert "Ingeniería de Software" in h06["sesiones_involucradas"]
    assert h06["alternativas"] and all(a["tipo"] == "cambio_franja" for a in h06["alternativas"])
    alt = next(a for a in h06["alternativas"] if not a["advertencias"])
    r = post("/api/grilla/conciliar", "coordinador_s2", {
        "sesion_id": h06["sesion_objetivo_id"], "nuevo_dia": alt["dia"], "nueva_hora_inicio": alt["hora_inicio"],
        "nueva_hora_fin": alt["hora_fin"], "nuevo_bloque_inicio": alt["bloque_inicio"],
        "nuevo_bloque_fin": alt["bloque_fin"], "nueva_sala_id": alt["sala_id"], "motivo": "PT46"})
    assert r.status_code == 200
    despues = client.get("/api/grilla/conflictos").json()
    assert not [c for c in despues if "Liderazgo" in c["sesiones_involucradas"]]


def test_PT47_H05_bloquea_y_no_reduce_cupo(db):
    conf = client.get("/api/grilla/conflictos").json()
    h05 = next(c for c in conf if c["regla_codigo"] == "H05")
    assert h05["severidad"] == "bloqueante"
    assert all(a["tipo"] == "cambio_sala" for a in h05["alternativas"])
    sec_id = h05["secciones_ids"][0]
    prop = client.get("/api/versiones").json()
    lid = next(v for v in prop if v["asignatura_codigo"] == "5102")
    for estado in ["en_revision"]:
        assert post("/api/versiones/avanzar-estado", "coordinador_s2",
                    {"propuesta_id": lid["propuesta_id"], "nuevo_estado": estado, "autorizado_por": "x"}).status_code == 200
    r = post("/api/versiones/avanzar-estado", "coordinador_s2",
             {"propuesta_id": lid["propuesta_id"], "nuevo_estado": "validado", "autorizado_por": "x"})
    assert r.status_code == 400 and "H05" in r.json()["detail"]
    assert db.query(Seccion).get(sec_id).cupo == 35  # no se reduce el cupo automáticamente


# --- PT48–PT53: fórmulas de los indicadores ---------------------------------------------------

def test_PT48_K3_secciones_afectadas_sin_doble_conteo():
    evaluadas = set(range(1, 25))
    assert F.k3(evaluadas, [[1, 2], [1]]) == (2, 24, 8.33)  # H02 afecta A y B; H05 afecta A
    assert F.k3(evaluadas, []) == (0, 24, 0.0)


def test_PT49_K4_respuesta_a_plazo():
    corte = datetime(2026, 1, 20)
    reqs = [("2026-01-10", datetime(2026, 1, 9)), ("2026-01-10", datetime(2026, 1, 10, 23, 0)),
            ("2026-01-12", datetime(2026, 1, 11)), ("2026-01-12", datetime(2026, 1, 14)),
            ("2026-01-15", None), ("2026-02-01", None)]  # la última es futura
    assert F.k4(reqs, corte) == (3, 5, 60.0)


def test_PT50_K5_conflictos_cerrados_a_plazo():
    corte = datetime(2026, 1, 30)
    pl = datetime(2026, 1, 20)
    datos = [(pl, pl - timedelta(days=1))] * 7 + [(pl, pl + timedelta(days=2))] * 2 + [(pl, None)]
    assert F.k5(datos, corte) == (7, 10, 70.0)


def test_PT51_K6_publicacion_oportuna_incluye_faltantes():
    corte = datetime(2026, 3, 1)
    hito = "2026-02-15"
    datos = ([(hito, datetime(2026, 2, 10))] * 36 + [(hito, datetime(2026, 2, 20))] * 2 + [(hito, None)] * 2)
    assert F.k6(datos, corte) == (36, 40, 90.0)


def test_PT52_K7_estabilidad_cuenta_cada_seccion_una_vez():
    publicadas = set(range(40))
    cambios = [1, 1, 1, 1, 2, 3, 4, 5]  # cinco secciones distintas, una modificada cuatro veces
    assert F.k7(publicadas, cambios) == (35, 40, 87.5)


def test_PT53_sin_poblacion_es_NC_no_cero():
    assert F.k3(set(), [])[2] is None
    assert F.k7(set(), [])[2] is None
    data = client.get("/api/kpi?escuela_id=2").json()  # Minas y Mecánica: sin registros
    assert all(k["estado"] == "nc" and k["valor"] is None and k["motivo_nc"] for k in data["kpis"])


def test_PT54_filtros_por_escuela_y_periodo_coinciden_con_sql_de_control(db):
    corte = "2026-01-20"
    data = client.get(f"/api/kpi?escuela_id=1&periodo_id=1&corte={corte}").json()
    k4 = next(k for k in data["kpis"] if k["id"] == "K4")
    control = db.execute(text(
        "SELECT COUNT(*) FROM requerimiento_docente WHERE escuela_id = 1 AND periodo_id = 1 "
        "AND fecha_limite <= :c"), {"c": corte}).scalar()
    assert k4["denominador"] == control == 5
    assert (k4["numerador"], k4["valor"]) == (3, 60.0)
    assert client.get("/api/kpi?periodo_id=2").json()["kpis"][0]["estado"] == "nc"
    # Resolver un caso cambia el KPI: K3 baja tras el caso demostrativo
    k3_antes = next(k for k in data["kpis"] if k["id"] == "K3")["numerador"]
    post("/api/demo/ejecutar-caso", "coordinador_s2")
    k3_despues = next(k for k in client.get("/api/kpi?escuela_id=1").json()["kpis"] if k["id"] == "K3")["numerador"]
    assert k3_despues < k3_antes


# --- PT55–PT56: canal algedónico --------------------------------------------------------------

def test_PT55_disparo_automatico_unico_con_reloj_simulado(db):
    asig = db.query(AsignaturaPlan).filter_by(codigo="23021").first()
    plazo = datetime(2026, 1, 20)
    req = RequerimientoDocente(escuela_id=1, prestador_id=1, asignatura_plan_id=asig.id, periodo_id=1,
                               fecha_limite="2026-01-20", estado="enviado")
    db.add(req)
    db.commit()
    clave = f"sin_respuesta:{req.id}"
    contar = lambda: db.query(AlertaAlgedonica).filter_by(clave_logica=clave).count()
    servicios.evaluar_alertas(db, plazo - timedelta(days=5))
    assert contar() == 0                      # a 5 días: sin alerta
    servicios.evaluar_alertas(db, plazo - timedelta(days=4))
    assert contar() == 1                      # a 4 días: alerta nueva
    servicios.evaluar_alertas(db, plazo - timedelta(days=3))
    assert contar() == 1                      # repetir: una sola alerta
    # Llega una respuesta válida: la alerta se cierra automáticamente con trazabilidad
    db.add(RespuestaDocente(requerimiento_id=req.id, revision=1, factibilidad="confirmado", responsable="Jefe"))
    db.commit()
    servicios.evaluar_alertas(db, plazo - timedelta(days=2))
    alerta = db.query(AlertaAlgedonica).filter_by(clave_logica=clave).first()
    assert alerta.estado == "cerrada" and alerta.fecha_cierre and "automático" in alerta.motivo_cierre


def test_PT56_S5_recibe_decide_y_cierra():
    assert client.get("/api/algedonico").json()["activo"]
    assert post("/api/algedonico/recibir", "politica_s5").status_code == 400  # aún en S2
    assert post("/api/algedonico/directo-s5", "director_escuela").status_code == 200
    assert post("/api/algedonico/cerrar", "politica_s5", {"decision": "x"}).status_code == 400  # sin recibir
    assert post("/api/algedonico/recibir", "coordinador_s2").status_code == 403
    r = post("/api/algedonico/recibir", "politica_s5")
    assert r.status_code == 200 and r.json()["estado"] == "en_gestion" and r.json()["fecha_recepcion"]
    assert post("/api/algedonico/cerrar", "politica_s5", {}).status_code == 400  # sin decisión
    r = post("/api/algedonico/cerrar", "politica_s5",
             {"decision": "Se autoriza contratar docente adjunto para Química General.", "motivo": "Decisión S5"})
    assert r.status_code == 200 and r.json()["estado"] == "cerrada"
    exp = client.get("/api/algedonico/expedientes").json()[0]
    assert exp["via"] == "alerta_directa_s5" and exp["recibida_por"] and exp["decision_tomada"]
    acciones = [b["accion"] for b in client.get("/api/bitacora", headers={"X-Rol": "politica_s5"}).json()]
    assert {"ALERTA_ALGEDONICA_DISPARADA", "ALERTA_ALGEDONICA_DIRECTA_S5", "ALERTA_RECIBIDA_S5",
            "ALERTA_CERRADA_S5"} <= set(acciones)


# --- PT57, PT60: versiones y publicación ------------------------------------------------------

def _resolver_bloqueos_y_aprobar_todo():
    post("/api/demo/ejecutar-caso", "coordinador_s2")
    h05 = next(c for c in client.get("/api/grilla/conflictos").json() if c["regla_codigo"] == "H05")
    alt = h05["alternativas"][0]
    post("/api/grilla/conciliar", "coordinador_s2",
         {"sesion_id": h05["sesion_objetivo_id"], "nueva_sala_id": alt["sala_id"], "motivo": "H05: sala con aforo"})
    _aprobar_pendientes()


def _aprobar_pendientes():
    versiones = client.get("/api/versiones").json()
    for v in versiones:
        ultima = all(not (o["asignatura_codigo"] == v["asignatura_codigo"] and o["numero_version"] > v["numero_version"])
                     for o in versiones)
        if not ultima or v["estado"] in ("aprobado", "publicado"):
            continue
        pasos = {"borrador": ["en_revision", "validado", "aprobado"], "en_revision": ["validado", "aprobado"],
                 "validado": ["aprobado"]}[v["estado"]]
        for estado in pasos:
            rol = "autoridad_s3" if estado == "aprobado" else "coordinador_s2"
            r = post("/api/versiones/avanzar-estado", rol, {"propuesta_id": v["propuesta_id"], "nuevo_estado": estado,
                     "autorizado_por": rol, "fundamento": "Revalidado sin bloqueos"})
            assert r.status_code == 200, r.text


def test_PT57_cambio_publicado_genera_version_diff_aviso_y_log(db):
    _resolver_bloqueos_y_aprobar_todo()
    assert post("/api/programacion/publicar", "autoridad_s3", {"periodo_id": 1}).status_code == 200
    # Cambio posterior con motivo: mover Cálculo Diferencial (publicado) al viernes
    calc = next(s for s in client.get("/api/grilla").json() if s["asignatura_codigo"] == "23011")
    r = post("/api/grilla/conciliar", "coordinador_s2", {
        "sesion_id": calc["id"], "nuevo_dia": "VIERNES", "nueva_hora_inicio": "08:00", "nueva_hora_fin": "09:30",
        "nuevo_bloque_inicio": 1, "nuevo_bloque_fin": 2, "motivo": "Cambio solicitado por la Escuela"})
    assert r.status_code == 200
    versiones = [v for v in client.get("/api/versiones").json() if v["asignatura_codigo"] == "23011"]
    assert [v["numero_version"] for v in versiones] == [1, 2]
    v1, v2 = versiones
    assert v1["estado"] == "publicado" and v2["estado"] == "borrador"  # la anterior queda intacta
    _aprobar_pendientes()
    assert post("/api/programacion/publicar", "autoridad_s3", {"periodo_id": 1}).status_code == 200
    diff = client.get(f"/api/versiones/{v2['propuesta_id']}/comparar").json()
    assert {d["campo"] for d in diff["diferencias"]} >= {"dia"}
    assert diff["autorizacion"]["fundamento"] and diff["motivo"]
    assert db.query(CambioHorario).filter_by(es_cambio_bloque=True).count() == 1
    avisos = client.get("/api/avisos").json()
    assert len(avisos) == 1 and "VIERNES" in avisos[0]["mensaje"]
    prog = client.get("/api/programacion").json()
    assert prog["vigente"]["numero_version"] == 2 and sum(h["vigente"] for h in prog["historial"]) == 1
    k7 = next(k for k in client.get("/api/kpi").json()["kpis"] if k["id"] == "K7")
    assert (k7["numerador"], k7["denominador"]) == (3, 4)


def test_PT60_nunca_dos_programaciones_vigentes(db):
    _resolver_bloqueos_y_aprobar_todo()
    assert post("/api/programacion/publicar", "autoridad_s3", {"periodo_id": 1}).status_code == 200
    assert post("/api/programacion/publicar", "autoridad_s3", {"periodo_id": 1}).status_code == 400
    db.add(ProgramacionPeriodo(periodo_id=1, numero_version=99, vigente=True, publicada_por="x", total_secciones=0))
    with pytest.raises(IntegrityError):  # índice único parcial: una vigente por período
        db.commit()
    db.rollback()
    assert db.query(ProgramacionPeriodo).filter_by(periodo_id=1, vigente=True).count() == 1


# --- PT58–PT59: seguridad -----------------------------------------------------------------------

def test_PT58_estudiante_no_muta_por_api(db):
    antes = db.query(Seccion).count(), db.query(RequerimientoDocente).count()
    for url, body in [("/api/versiones/avanzar-estado", {"propuesta_id": 1, "nuevo_estado": "en_revision",
                                                         "autorizado_por": "x"}),
                      ("/api/grilla/generar-nivel", {"periodo_id": 1, "nivel": 10}),
                      ("/api/solicitudes", {"escuela_id": 1, "prestador_id": 1, "asignatura_plan_id": 1,
                                            "periodo_id": 1, "fecha_limite": "2026-12-31"})]:
        assert post(url, "usuario_consulta", body).status_code == 403
    db.expire_all()
    assert (db.query(Seccion).count(), db.query(RequerimientoDocente).count()) == antes


def test_PT59_modo_autenticado_ignora_rol_declarado_por_cliente():
    assert client.post("/api/auth/login", json={"username": "estudiante_consulta", "password": "mal"}).status_code == 401
    tok = client.post("/api/auth/login", json={"username": "estudiante_consulta", "password": "consulta2026"}).json()
    assert tok["rol"] == "usuario_consulta"
    # Suplantación: token de estudiante + X-Rol de coordinador => se usa el rol de la sesión
    r = post("/api/demo/ejecutar-caso", rol="coordinador_s2", token=tok["token"])
    assert r.status_code == 403
    yo = client.get("/api/auth/yo", headers={"Authorization": f"Bearer {tok['token']}", "X-Rol": "autoridad_s3"}).json()
    assert yo["autenticado"] and yo["rol"] == "usuario_consulta"
    coord = client.post("/api/auth/login", json={"username": "coordinador_s2", "password": "coord2026"}).json()
    assert post("/api/demo/ejecutar-caso", token=coord["token"]).status_code == 200
    assert client.get("/api/auth/yo", headers={"Authorization": "Bearer manipulado"}).status_code == 401
