"""Unit tests for pure rules engine (H01 - H08) in SIGHA.
"""
import pytest
from app.rules.engine import MotorReglasHorarias, SesionEvaluacion


def test_h01_colision_docente():
    motor = MotorReglasHorarias()
    s1 = SesionEvaluacion(
        id=1, propuesta_id=1, seccion_id=1, seccion_numero=1,
        asignatura_codigo="23011", asignatura_nombre="Cálculo Diferencial",
        nivel_curricular=1, es_obligatoria=True, tipo_sesion="Teoría",
        dia="LUNES", bloque_inicio=1, bloque_fin=2, hora_inicio="08:00", hora_fin="09:30",
        docente_id=10, docente_alias="Docente 01 (Matemáticas)", docente_confirmado=True,
        sala_id=1, sala_codigo="CETEC-101", sala_tipo="Aula Teórica", sala_capacidad=45,
        cupo_seccion=30
    )
    s2 = SesionEvaluacion(
        id=2, propuesta_id=2, seccion_id=2, seccion_numero=1,
        asignatura_codigo="23012", asignatura_nombre="Álgebra",
        nivel_curricular=1, es_obligatoria=True, tipo_sesion="Teoría",
        dia="LUNES", bloque_inicio=1, bloque_fin=2, hora_inicio="08:00", hora_fin="09:30",
        docente_id=10, docente_alias="Docente 01 (Matemáticas)", docente_confirmado=True,
        sala_id=2, sala_codigo="CETEC-102", sala_tipo="Aula Teórica", sala_capacidad=45,
        cupo_seccion=30
    )
    conflictos = motor.validar_sesiones([s1, s2])
    codigos = [c.regla_codigo for c in conflictos]
    assert "H01" in codigos
    conf = next(c for c in conflictos if c.regla_codigo == "H01")
    assert conf.severidad == "bloqueante"
    assert "Docente 01" in conf.recursos_involucrados


def test_h02_superposicion_sala():
    motor = MotorReglasHorarias()
    s1 = SesionEvaluacion(
        id=1, propuesta_id=1, seccion_id=1, seccion_numero=1,
        asignatura_codigo="23011", asignatura_nombre="Cálculo Diferencial",
        nivel_curricular=1, es_obligatoria=True, tipo_sesion="Teoría",
        dia="LUNES", bloque_inicio=1, bloque_fin=2, hora_inicio="08:00", hora_fin="09:30",
        docente_id=10, docente_alias="Docente 01", docente_confirmado=True,
        sala_id=5, sala_codigo="CETEC-202", sala_tipo="Aula Teórica", sala_capacidad=35,
        cupo_seccion=30
    )
    s2 = SesionEvaluacion(
        id=2, propuesta_id=2, seccion_id=2, seccion_numero=1,
        asignatura_codigo="23012", asignatura_nombre="Álgebra",
        nivel_curricular=1, es_obligatoria=True, tipo_sesion="Teoría",
        dia="LUNES", bloque_inicio=1, bloque_fin=2, hora_inicio="08:00", hora_fin="09:30",
        docente_id=11, docente_alias="Docente 02", docente_confirmado=True,
        sala_id=5, sala_codigo="CETEC-202", sala_tipo="Aula Teórica", sala_capacidad=35,
        cupo_seccion=30
    )
    conflictos = motor.validar_sesiones([s1, s2])
    codigos = [c.regla_codigo for c in conflictos]
    assert "H02" in codigos
    conf = next(c for c in conflictos if c.regla_codigo == "H02")
    assert conf.severidad == "bloqueante"
    assert "CETEC-202" in conf.recursos_involucrados


def test_intervalos_contiguos_sin_solapamiento():
    """Prueba 3: Sesión 1 termina a las 09:30 y Sesión 2 comienza a las 09:30.
    NO debe generar conflicto porque operan en [inicio, fin) semiabierto.
    """
    motor = MotorReglasHorarias()
    s1 = SesionEvaluacion(
        id=1, propuesta_id=1, seccion_id=1, seccion_numero=1,
        asignatura_codigo="23011", asignatura_nombre="Cálculo Diferencial",
        nivel_curricular=1, es_obligatoria=True, tipo_sesion="Teoría",
        dia="LUNES", bloque_inicio=1, bloque_fin=2, hora_inicio="08:00", hora_fin="09:30",
        docente_id=10, docente_alias="Docente 01", docente_confirmado=True,
        sala_id=5, sala_codigo="CETEC-202", sala_tipo="Aula Teórica", sala_capacidad=35,
        cupo_seccion=30
    )
    s2 = SesionEvaluacion(
        id=2, propuesta_id=2, seccion_id=2, seccion_numero=1,
        asignatura_codigo="23012", asignatura_nombre="Álgebra",
        nivel_curricular=1, es_obligatoria=True, tipo_sesion="Teoría",
        dia="LUNES", bloque_inicio=3, bloque_fin=4, hora_inicio="09:30", hora_fin="11:00",
        docente_id=10, docente_alias="Docente 01", docente_confirmado=True,  # Mismo docente!
        sala_id=5, sala_codigo="CETEC-202", sala_tipo="Aula Teórica", sala_capacidad=35,  # Misma sala!
        cupo_seccion=30
    )
    conflictos = motor.validar_sesiones([s1, s2])
    assert len(conflictos) == 0, f"No debería haber conflicto, pero se detectó: {conflictos}"


def test_h05_capacidad_aula_insuficiente():
    """Prueba 4: Sala con capacidad 30 y 35 cupos propuestos.
    Debe detectar H05 con valores explícitos 35 y 30.
    """
    motor = MotorReglasHorarias()
    s1 = SesionEvaluacion(
        id=1, propuesta_id=1, seccion_id=1, seccion_numero=1,
        asignatura_codigo="5102", asignatura_nombre="Taller de Liderazgo",
        nivel_curricular=10, es_obligatoria=True, tipo_sesion="Teoría",
        dia="MARTES", bloque_inicio=1, bloque_fin=2, hora_inicio="08:00", hora_fin="09:30",
        docente_id=12, docente_alias="Docente 03", docente_confirmado=True,
        sala_id=8, sala_codigo="CETEC-201", sala_tipo="Aula Teórica", sala_capacidad=30,
        cupo_seccion=35  # 35 > 30!
    )
    conflictos = motor.validar_sesiones([s1])
    codigos = [c.regla_codigo for c in conflictos]
    assert "H05" in codigos
    conf = next(c for c in conflictos if c.regla_codigo == "H05")
    assert conf.severidad == "bloqueante"  # Informe 3: H05 es bloqueante
    assert "35" in conf.descripcion and "30" in conf.descripcion


def test_h03_incompatibilidad_tipo_sala():
    """Prueba 5: Laboratorio asignado en aula teórica."""
    motor = MotorReglasHorarias()
    s1 = SesionEvaluacion(
        id=1, propuesta_id=1, seccion_id=1, seccion_numero=1,
        asignatura_codigo="23014", asignatura_nombre="Fundamentos de Programación",
        nivel_curricular=3, es_obligatoria=True, tipo_sesion="Laboratorio",
        dia="MIERCOLES", bloque_inicio=3, bloque_fin=4, hora_inicio="09:45", hora_fin="11:15",
        docente_id=14, docente_alias="Docente 04", docente_confirmado=True,
        sala_id=2, sala_codigo="CETEC-102", sala_tipo="Aula Teórica", sala_capacidad=40,
        cupo_seccion=25
    )
    conflictos = motor.validar_sesiones([s1])
    codigos = [c.regla_codigo for c in conflictos]
    assert "H03" in codigos
    conf = next(c for c in conflictos if c.regla_codigo == "H03")
    assert conf.severidad == "bloqueante"


def test_docente_no_confirmado():
    """Prueba 6: Docente en propuesta pero no confirmado por el prestador."""
    motor = MotorReglasHorarias()
    s1 = SesionEvaluacion(
        id=1, propuesta_id=1, seccion_id=1, seccion_numero=1,
        asignatura_codigo="23011", asignatura_nombre="Cálculo Diferencial",
        nivel_curricular=1, es_obligatoria=True, tipo_sesion="Teoría",
        dia="LUNES", bloque_inicio=1, bloque_fin=2, hora_inicio="08:00", hora_fin="09:30",
        docente_id=10, docente_alias="Docente 01", docente_confirmado=False,  # NO CONFIRMADO!
        sala_id=1, sala_codigo="CETEC-101", sala_tipo="Aula Teórica", sala_capacidad=45,
        cupo_seccion=30
    )
    conflictos = motor.validar_sesiones([s1])
    codigos = [c.regla_codigo for c in conflictos]
    assert "H_DOC_NO_CONF" in codigos
    conf = next(c for c in conflictos if c.regla_codigo == "H_DOC_NO_CONF")
    assert conf.severidad == "bloqueante"


def test_h06_cruce_obligatorias_mismo_nivel():
    """Prueba 7: Dos asignaturas obligatorias de 10º nivel coinciden."""
    motor = MotorReglasHorarias(h06_bloqueante=False)
    s1 = SesionEvaluacion(
        id=1, propuesta_id=1, seccion_id=1, seccion_numero=1,
        asignatura_codigo="5102", asignatura_nombre="Taller de Liderazgo",
        nivel_curricular=10, es_obligatoria=True, tipo_sesion="Teoría",
        dia="MARTES", bloque_inicio=3, bloque_fin=4, hora_inicio="09:45", hora_fin="11:15",
        docente_id=12, docente_alias="Docente 03", docente_confirmado=True,
        sala_id=1, sala_codigo="CETEC-101", sala_tipo="Aula Teórica", sala_capacidad=45,
        cupo_seccion=30
    )
    s2 = SesionEvaluacion(
        id=2, propuesta_id=2, seccion_id=2, seccion_numero=1,
        asignatura_codigo="5105", asignatura_nombre="Dirección Estratégica",
        nivel_curricular=10, es_obligatoria=True, tipo_sesion="Teoría",
        dia="MARTES", bloque_inicio=3, bloque_fin=4, hora_inicio="09:45", hora_fin="11:15",
        docente_id=15, docente_alias="Docente 05", docente_confirmado=True,
        sala_id=2, sala_codigo="CETEC-102", sala_tipo="Aula Teórica", sala_capacidad=45,
        cupo_seccion=30
    )
    conflictos = motor.validar_sesiones([s1, s2])
    codigos = [c.regla_codigo for c in conflictos]
    assert "H06" in codigos
    conf = next(c for c in conflictos if c.regla_codigo == "H06")
    assert conf.severidad == "condicionada"


def _sesion(**kw):
    base = dict(
        id=1, propuesta_id=1, seccion_id=1, seccion_numero=1,
        asignatura_codigo="5102", asignatura_nombre="Taller de Liderazgo",
        nivel_curricular=10, es_obligatoria=True, tipo_sesion="Teoría",
        dia="MARTES", bloque_inicio=3, bloque_fin=4, hora_inicio="09:45", hora_fin="11:15",
        docente_id=12, docente_alias="Docente 03", docente_confirmado=True,
        sala_id=1, sala_codigo="CETEC-101", sala_tipo="Aula Teórica", sala_capacidad=45,
        cupo_seccion=30,
    )
    base.update(kw)
    return SesionEvaluacion(**base)


SALAS = [
    {"id": 1, "codigo": "CETEC-101", "capacidad": 45, "tipo": "Aula Teórica"},
    {"id": 2, "codigo": "CETEC-102", "capacidad": 45, "tipo": "Aula Teórica"},
    {"id": 3, "codigo": "CETEC-103", "capacidad": 45, "tipo": "Aula Teórica"},
]


def test_h06_alternativas_solo_cambian_horario():
    """Un tope curricular no se resuelve cambiando de sala: todas las alternativas cambian la franja."""
    motor = MotorReglasHorarias()
    s1 = _sesion()
    s2 = _sesion(id=2, propuesta_id=2, seccion_id=2, asignatura_codigo="5105",
                 asignatura_nombre="Dirección Estratégica", docente_id=15, sala_id=2, sala_codigo="CETEC-102")
    alts = motor.buscar_alternativas_compatibles(s1, [s1, s2], SALAS, regla_codigo="H06")
    assert alts, "Debe proponer al menos una franja alternativa"
    assert all(a["tipo"] == "cambio_franja" for a in alts)
    assert all((a["dia"], a["hora_inicio"]) != ("MARTES", "09:45") for a in alts)


def test_h05_alternativas_solo_cambian_sala_con_capacidad():
    """Un déficit de aforo no se resuelve moviendo la hora: se proponen salas con capacidad suficiente."""
    motor = MotorReglasHorarias()
    s1 = _sesion(sala_id=9, sala_codigo="CETEC-201", sala_capacidad=30, cupo_seccion=35)
    alts = motor.buscar_alternativas_compatibles(s1, [s1], SALAS, regla_codigo="H05")
    assert alts
    assert all(a["tipo"] == "cambio_sala" for a in alts)
