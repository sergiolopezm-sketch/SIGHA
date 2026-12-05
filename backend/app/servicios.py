"""Servicios de dominio de SIGHA: evaluación de reglas, persistencia de conflictos, indicadores,
canal algedónico automático y avisos de cambio. Se separan de las rutas para poder probarlos.
"""
import os
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Set, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.models import (
    AlertaAlgedonica, AsignaturaPlan, AvisoCambio, Bitacora, CambioHorario, CombinacionCurricular,
    ConflictoSesion, Escuela, Hito, Periodo, PlanCurricular, Programa, ProgramacionPeriodo,
    PropuestaHorario, PublicacionVersion, RequerimientoDocente, RespuestaDocente, Seccion, Sesion,
    ValidacionConflicto,
)
from app.kpi import formulas as F
from app.rules.engine import MotorReglasHorarias, SesionEvaluacion

# Parámetros del piloto (supuestos configurables, no normas ULS)
PLAZO_RESOLUCION_CONFLICTO_DIAS = int(os.environ.get("SIGHA_PLAZO_CONFLICTO_DIAS", "3"))
UMBRAL_ALERTA_DIAS = int(os.environ.get("SIGHA_UMBRAL_ALERTA_DIAS", "4"))


def ahora() -> datetime:
    """Reloj del sistema. SIGHA_RELOJ (ISO 8601) permite simular la fecha en pruebas y demos."""
    simulado = os.environ.get("SIGHA_RELOJ")
    # UTC sin zona, igual que las marcas de auditoría (datetime.utcnow) para que todo sea comparable
    return datetime.fromisoformat(simulado) if simulado else datetime.now(timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------------------------
# Evaluación de reglas sobre la programación (versión más reciente de cada sección)
# ---------------------------------------------------------------------------------------------

def ultimas_propuestas(db: Session, periodo_id: Optional[int] = None) -> List[PropuestaHorario]:
    q = db.query(Seccion)
    if periodo_id:
        q = q.filter(Seccion.periodo_id == periodo_id)
    out = []
    for sec in q.all():
        p = (db.query(PropuestaHorario).filter_by(seccion_id=sec.id)
             .order_by(PropuestaHorario.numero_version.desc()).first())
        if p:
            out.append(p)
    return out


def _sesion_evaluacion(s: Sesion, prop: PropuestaHorario) -> SesionEvaluacion:
    sec, asig = prop.seccion, prop.seccion.asignatura
    return SesionEvaluacion(
        id=s.id, propuesta_id=prop.id, seccion_id=sec.id, seccion_numero=sec.numero,
        asignatura_codigo=asig.codigo, asignatura_nombre=asig.nombre, nivel_curricular=asig.nivel,
        es_obligatoria=asig.obligatoria, tipo_sesion=s.tipo, dia=s.dia, bloque_inicio=s.bloque_inicio,
        bloque_fin=s.bloque_fin, hora_inicio=s.hora_inicio, hora_fin=s.hora_fin, docente_id=s.docente_id,
        docente_alias=s.docente.alias if s.docente else None, docente_confirmado=True,
        sala_id=s.sala_id, sala_codigo=s.sala.codigo if s.sala else None,
        sala_tipo=s.sala.tipo if s.sala else None, sala_capacidad=s.sala.capacidad if s.sala else 0,
        cupo_seccion=sec.cupo,
    )


def motor_para(db: Session, periodo_id: Optional[int] = None) -> MotorReglasHorarias:
    q = db.query(CombinacionCurricular).filter_by(vigente=True)
    if periodo_id:
        q = q.filter_by(periodo_id=periodo_id)
    combinaciones = [set(c.codigos.split(",")) for c in q.all()]
    return MotorReglasHorarias(h06_bloqueante=False, combinaciones=combinaciones)


def evaluar_programacion(db: Session, periodo_id: Optional[int] = None):
    """Devuelve (motor, sesiones evaluadas, conflictos detectados) sobre la última versión de cada sección."""
    props = ultimas_propuestas(db, periodo_id)
    eval_list = [_sesion_evaluacion(s, p) for p in props for s in p.sesiones]
    motor = motor_para(db, periodo_id)
    return motor, eval_list, motor.validar_sesiones(eval_list)


def sincronizar_conflictos(db: Session, momento: Optional[datetime] = None) -> List[ValidacionConflicto]:
    """Persiste los conflictos detectados con un identificador lógico estable (regla + sesiones).
    - Conflicto nuevo: se abre con plazo de resolución.
    - Conflicto persistido que ya no se detecta tras revalidar: se cierra con fecha de cierre.
    Varias detecciones del mismo conflicto no crean conflictos nuevos (K5)."""
    momento = momento or ahora()
    _, eval_list, detectados = evaluar_programacion(db)
    por_sesion = {e.id: e for e in eval_list}
    claves = {}
    for c in detectados:
        clave = f"{c.regla_codigo}:" + "-".join(str(i) for i in sorted(set(c.sesiones_ids)))
        claves[clave] = c
    abiertos = {v.clave_logica: v for v in db.query(ValidacionConflicto)
                .filter(ValidacionConflicto.fecha_cierre.is_(None)).all()}
    for clave, c in claves.items():
        if clave in abiertos:
            continue
        primera = por_sesion[c.sesiones_ids[0]]
        v = ValidacionConflicto(
            propuesta_id=primera.propuesta_id, regla_codigo=c.regla_codigo, severidad=c.severidad,
            recursos_involucrados=c.recursos_involucrados[:200], sesiones_involucradas=c.sesiones_involucradas[:200],
            descripcion=c.descripcion, estado="abierto", responsable=c.responsable_resolucion[:100],
            fecha_deteccion=momento, clave_logica=clave,
            fecha_limite_resolucion=momento + timedelta(days=PLAZO_RESOLUCION_CONFLICTO_DIAS),
            clase_dato="operativo",
        )
        for sid in sorted(set(c.sesiones_ids)):
            v.participantes.append(ConflictoSesion(sesion_id=sid, seccion_id=por_sesion[sid].seccion_id))
        db.add(v)
    for clave, v in abiertos.items():
        if clave not in claves:
            v.estado = "resuelto"
            v.fecha_cierre = momento
            v.solucion = "Cerrado tras revalidar: el motor ya no detecta el conflicto."
    db.commit()
    return db.query(ValidacionConflicto).all()


# ---------------------------------------------------------------------------------------------
# Ámbito: escuela de cada sección y requerimiento
# ---------------------------------------------------------------------------------------------

def escuela_de_seccion(sec: Seccion) -> Optional[int]:
    plan = sec.asignatura.plan
    return plan.programa.escuela_id if plan and plan.programa else None


def _en_ambito(sec: Seccion, escuela_id: Optional[int], periodo_id: Optional[int]) -> bool:
    if periodo_id and sec.periodo_id != periodo_id:
        return False
    if escuela_id and escuela_de_seccion(sec) != escuela_id:
        return False
    return True


# ---------------------------------------------------------------------------------------------
# Indicadores K3–K7 con filtros y corte
# ---------------------------------------------------------------------------------------------

def _primera_respuesta_valida(req: RequerimientoDocente) -> Optional[datetime]:
    validas = [r.fecha_respuesta for r in req.respuestas if r.factibilidad in ("confirmado", "condicionado")]
    return min(validas) if validas else None


def _primera_publicacion(db: Session, seccion_id: int) -> Optional[datetime]:
    return (db.query(func.min(ProgramacionPeriodo.fecha_publicacion))
            .join(PublicacionVersion, PublicacionVersion.programacion_id == ProgramacionPeriodo.id)
            .join(PropuestaHorario, PublicacionVersion.propuesta_id == PropuestaHorario.id)
            .filter(PropuestaHorario.seccion_id == seccion_id).scalar())


def _hito(db: Session, periodo_id: int, tipo: str) -> Optional[str]:
    h = db.query(Hito).filter_by(periodo_id=periodo_id, tipo=tipo).first()
    return h.fecha_limite if h else None


def calcular_kpis(db: Session, escuela_id: Optional[int] = None, periodo_id: Optional[int] = None,
                  corte: Optional[datetime] = None) -> List[F.ResultadoKpi]:
    corte = corte or ahora()
    sincronizar_conflictos(db)
    secciones = [s for s in db.query(Seccion).all() if _en_ambito(s, escuela_id, periodo_id)]
    ids_secciones = {s.id for s in secciones}
    resultados: List[F.ResultadoKpi] = []

    # K3
    _, eval_list, detectados = evaluar_programacion(db, periodo_id)
    evaluadas = {e.seccion_id for e in eval_list} & ids_secciones
    sec_de_sesion = {e.id: e.seccion_id for e in eval_list}
    grupos = [[sec_de_sesion[i] for i in c.sesiones_ids] for c in detectados if c.severidad == "bloqueante"]
    n, d, v = F.k3(evaluadas, grupos)
    resultados.append(F.ResultadoKpi(
        "K3", "Secciones con conflictos bloqueantes abiertos",
        "100 × secciones afectadas por ≥1 bloqueo abierto / secciones evaluadas", n, d, v, 0.0, "min",
        None if v is not None else "No hay secciones evaluadas en el ámbito seleccionado.",
        [f"{c.regla_codigo}: {c.sesiones_involucradas}" for c in detectados if c.severidad == "bloqueante"
         and set(sec_de_sesion[i] for i in c.sesiones_ids) & evaluadas]))

    # K4
    reqs = db.query(RequerimientoDocente).all()
    reqs = [r for r in reqs if (not escuela_id or r.escuela_id == escuela_id)
            and (not periodo_id or r.periodo_id == periodo_id)]
    n, d, v = F.k4([(r.fecha_limite, _primera_respuesta_valida(r)) for r in reqs], corte)
    resultados.append(F.ResultadoKpi(
        "K4", "Requerimientos docentes respondidos a plazo",
        "100 × vencidos con primera respuesta válida a tiempo / requerimientos vencidos al corte", n, d, v, 100.0, "max",
        None if v is not None else "Ningún requerimiento tiene su plazo vencido a la fecha de corte.",
        [f"{r.asignatura.codigo} {r.asignatura.nombre}: plazo {r.fecha_limite}, primera respuesta "
         f"{_primera_respuesta_valida(r).strftime('%Y-%m-%d %H:%M') if _primera_respuesta_valida(r) else 'sin respuesta'}"
         for r in reqs if F.fin_del_dia(r.fecha_limite) <= corte]))

    # K5
    conflictos = [c for c in db.query(ValidacionConflicto).all()
                  if c.fecha_limite_resolucion and c.fecha_deteccion <= corte
                  and {p.seccion_id for p in c.participantes} & ids_secciones]
    n, d, v = F.k5([(c.fecha_limite_resolucion, c.fecha_cierre) for c in conflictos], corte)
    resultados.append(F.ResultadoKpi(
        "K5", "Conflictos cerrados oportunamente",
        "100 × conflictos vencidos cerrados a plazo / conflictos vencidos al corte", n, d, v, 100.0, "max",
        None if v is not None else
        f"Ningún conflicto ha alcanzado su plazo de resolución ({PLAZO_RESOLUCION_CONFLICTO_DIAS} días, parámetro piloto).",
        [f"{c.regla_codigo} (plazo {c.fecha_limite_resolucion:%Y-%m-%d %H:%M}): "
         f"{'cerrado ' + c.fecha_cierre.strftime('%Y-%m-%d %H:%M') if c.fecha_cierre else 'abierto'}"
         for c in conflictos]))

    # K6 — demanda exigible: cada requerimiento × secciones estimadas (incluye secciones sin propuesta)
    req_secciones = []
    for r in reqs:
        hito = _hito(db, r.periodo_id, "publicacion")
        if not hito:
            continue
        secs = [s for s in r.secciones if s.id in ids_secciones] if escuela_id or periodo_id else list(r.secciones)
        pubs = sorted([p for p in (_primera_publicacion(db, s.id) for s in secs) if p])
        for i in range(r.secciones_estimadas):
            req_secciones.append((hito, pubs[i] if i < len(pubs) else None))
    n, d, v = F.k6(req_secciones, corte)
    resultados.append(F.ResultadoKpi(
        "K6", "Secciones publicadas oportunamente",
        "100 × secciones requeridas publicadas dentro del hito / secciones requeridas al hito", n, d, v, 100.0, "max",
        None if v is not None else "El hito de publicación aún no vence a la fecha de corte o no hay demanda registrada."))

    # K7
    publicadas = {s.id for s in secciones if (p := _primera_publicacion(db, s.id)) and p <= corte}
    cambios = [c.seccion_id for c in db.query(CambioHorario).filter_by(es_cambio_bloque=True).all()
               if c.seccion_id and c.fecha_cambio <= corte]
    n, d, v = F.k7(publicadas, cambios)
    resultados.append(F.ResultadoKpi(
        "K7", "Estabilidad de horarios publicados",
        "100 × (secciones publicadas − secciones con cambio de bloque posterior) / secciones publicadas", n, d, v,
        100.0, "revisar",
        None if v is not None else "No hay secciones publicadas a la fecha de corte."))
    return resultados


# ---------------------------------------------------------------------------------------------
# Canal algedónico: disparo automático, deduplicación y cierre
# ---------------------------------------------------------------------------------------------

def evaluar_alertas(db: Session, momento: Optional[datetime] = None) -> Dict[str, int]:
    """Regla piloto: asignatura obligatoria del escenario, sin respuesta docente válida y con
    UMBRAL_ALERTA_DIAS días o menos para su plazo (incluye vencidos) => alerta en S2 (vía ordinaria).
    Si la condición desaparece (llega una respuesta válida), la alerta abierta se cierra automáticamente."""
    momento = momento or ahora()
    creadas = cerradas = 0
    for r in db.query(RequerimientoDocente).all():
        clave = f"sin_respuesta:{r.id}"
        abierta = (db.query(AlertaAlgedonica)
                   .filter(AlertaAlgedonica.clave_logica == clave, AlertaAlgedonica.estado != "cerrada").first())
        plazo = F.fin_del_dia(r.fecha_limite)
        sin_respuesta = _primera_respuesta_valida(r) is None
        dias_para_plazo = (plazo.date() - momento.date()).days  # días calendario (negativo = vencido)
        condicion = r.asignatura.obligatoria and sin_respuesta and dias_para_plazo <= UMBRAL_ALERTA_DIAS
        # Si S5 ya recibió y decidió sobre esta misma condición, no se vuelve a disparar
        decidida_por_s5 = (db.query(AlertaAlgedonica)
                           .filter(AlertaAlgedonica.clave_logica == clave, AlertaAlgedonica.estado == "cerrada",
                                   AlertaAlgedonica.fecha_recepcion.isnot(None)).first())
        if condicion and not abierta and not decidida_por_s5:
            dias = (plazo.date() - momento.date()).days
            db.add(AlertaAlgedonica(
                asignatura_plan_id=r.asignatura_plan_id, periodo_id=r.periodo_id, requerimiento_id=r.id,
                motivo=(f"Asignatura obligatoria sin respuesta docente válida; "
                        f"{'plazo vencido hace ' + str(-dias) + ' día(s)' if dias < 0 else 'faltan ' + str(dias) + ' día(s) para el plazo'}"
                        f" ({r.fecha_limite})."),
                regla_disparo=f"Sin respuesta válida y ≤ {UMBRAL_ALERTA_DIAS} días para el plazo (parámetro piloto)",
                clave_logica=clave, estado="abierta", nivel_actual="S2", via="escalamiento_ordinario",
                responsable_actual="Coordinador S2", fecha_disparo=momento,
                alternativas_examinadas="Pendiente: buscar docente alternativo con la unidad prestadora.",
                clase_dato="operativo"))
            db.add(Bitacora(actor="Sistema (regla automática)", rol="sistema", accion="ALERTA_ALGEDONICA_DISPARADA",
                            entidad="RequerimientoDocente", entidad_id=r.id, fecha=momento,
                            motivo=f"Regla: sin respuesta válida y ≤ {UMBRAL_ALERTA_DIAS} días para {r.fecha_limite}"))
            creadas += 1
        elif abierta and not sin_respuesta:
            abierta.estado = "cerrada"
            abierta.fecha_cierre = momento
            abierta.motivo_cierre = "Cierre automático: se registró una respuesta docente válida (condición revalidada)."
            abierta.decision_tomada = abierta.decision_tomada or "Condición resuelta por respuesta del prestador."
            db.add(Bitacora(actor="Sistema (revalidación)", rol="sistema", accion="ALERTA_ALGEDONICA_CERRADA",
                            entidad="AlertaAlgedonica", entidad_id=abierta.id, fecha=momento,
                            motivo=abierta.motivo_cierre))
            cerradas += 1
    db.commit()
    return {"creadas": creadas, "cerradas": cerradas}


# ---------------------------------------------------------------------------------------------
# Comparación de versiones y avisos de cambio
# ---------------------------------------------------------------------------------------------

def describir_sesiones(prop: PropuestaHorario) -> List[Dict]:
    return [{
        "tipo": s.tipo, "dia": s.dia, "bloques": f"{s.bloque_inicio:02d}-{s.bloque_fin:02d}",
        "horario": f"{s.hora_inicio}-{s.hora_fin}", "docente": s.docente.alias if s.docente else "Sin docente",
        "sala": s.sala.codigo if s.sala else "Sin sala", "cupo": prop.seccion.cupo,
    } for s in sorted(prop.sesiones, key=lambda x: (x.tipo, x.id))]


def comparar_propuestas(antes: PropuestaHorario, despues: PropuestaHorario) -> Dict:
    a, b = describir_sesiones(antes), describir_sesiones(despues)
    diferencias = []
    for i in range(max(len(a), len(b))):
        sa = a[i] if i < len(a) else {}
        sb = b[i] if i < len(b) else {}
        for campo in ("dia", "bloques", "horario", "docente", "sala", "cupo"):
            if sa.get(campo) != sb.get(campo):
                diferencias.append({"sesion": i + 1, "campo": campo, "antes": sa.get(campo), "despues": sb.get(campo)})
    cambio_bloque = any(d["campo"] in ("dia", "bloques", "horario") for d in diferencias)
    return {"antes": a, "despues": b, "diferencias": diferencias, "cambio_bloque": cambio_bloque}
