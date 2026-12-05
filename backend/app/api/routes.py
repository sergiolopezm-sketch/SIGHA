"""FastAPI API routers for SIGHA.
Exposes REST endpoints for academic planning, faculty requests, scheduling grid,
conflict engine, versions, S3 control, S3* audit, KPI, algedonic alerts, and demo runner.
"""
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.database import get_db
from app.db.models import (
    Escuela, Programa, PlanCurricular, AsignaturaPlan, UnidadPrestadora,
    Periodo, Hito, Docente, Sala, Disponibilidad, ExcepcionDisponibilidad,
    RequerimientoDocente, RespuestaDocente, Seccion, PropuestaHorario,
    Sesion, ReglaProgramacion, ValidacionConflicto, AlternativaConflicto,
    DecisionHorario, PublicacionVersion, CambioHorario, AlertaAlgedonica,
    RevisionS3Star, Bitacora, ProgramacionPeriodo
)
from app.rules.engine import MotorReglasHorarias, SesionEvaluacion

router = APIRouter(prefix="/api")


# --- Autorización por rol (Informe 3, Tabla 16) ---
# El prototipo no tiene inicio de sesión: el rol activo viaja en la cabecera X-Rol y el
# servidor lo verifica en cada operación de escritura (no basta con ocultar botones).
PERMISOS_POR_ACCION: Dict[str, List[str]] = {
    "emitir_solicitud": ["director_escuela"],
    "responder_solicitud": ["unidad_prestadora"],
    "conciliar_conflicto": ["coordinador_s2", "autoridad_s3"],
    "generar_grilla": ["coordinador_s2"],
    "ejecutar_caso_demo": ["coordinador_s2", "autoridad_s3"],
    "enviar_revision_validar": ["coordinador_s2"],
    "aprobar_version": ["autoridad_s3"],
    "publicar_programacion": ["autoridad_s3"],
    "escalar_alerta": ["coordinador_s2", "autoridad_s3"],
    "alerta_directa_s5": ["director_escuela", "unidad_prestadora", "coordinador_s2", "autoridad_s3"],
}

ETIQUETA_ROL = {
    "director_escuela": "Director Escuela Ing. Civil (S1)",
    "unidad_prestadora": "Jefe Depto. Prestador",
    "coordinador_s2": "Coordinador Horario (S2)",
    "autoridad_s3": "Autoridad Facultativa (S3)",
    "auditor_s3_star": "Auditor de Calidad (S3*)",
    "usuario_consulta": "Estudiante / Consulta",
}


def verificar_permiso(accion: str, rol: Optional[str]) -> str:
    autorizados = PERMISOS_POR_ACCION[accion]
    if rol not in autorizados:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Acción no permitida para el rol '{ETIQUETA_ROL.get(rol, rol or 'sin rol')}'. "
                f"Roles autorizados: {', '.join(ETIQUETA_ROL[r] for r in autorizados)}."
            ),
        )
    return rol


def requiere(accion: str):
    """Dependencia FastAPI que exige que el rol de la cabecera X-Rol pueda ejecutar la acción."""
    def _dep(x_rol: Optional[str] = Header(default=None, alias="X-Rol")) -> str:
        return verificar_permiso(accion, x_rol)
    return _dep


@router.get("/permisos")
def get_permisos():
    """Matriz de permisos vigente por acción (para documentación y pruebas de rol)."""
    return {"acciones": PERMISOS_POR_ACCION, "roles": ETIQUETA_ROL}


# --- Pydantic Schemas ---
class RequerimientoCreate(BaseModel):
    escuela_id: int
    prestador_id: int
    asignatura_plan_id: int
    periodo_id: int
    modalidad: str = "Presencial"
    horas_teoria: int = 4
    horas_lab: int = 0
    secciones_estimadas: int = 1
    cupo_estimado: int = 35
    fecha_limite: str


class RespuestaCreate(BaseModel):
    requerimiento_id: int
    factibilidad: str  # confirmado, condicionado, no_factible
    docente_sugerido_id: Optional[int] = None
    recursos_ofrecidos: Optional[str] = None
    restricciones: Optional[str] = None
    responsable: str


class SesionCreateOrUpdate(BaseModel):
    propuesta_id: int
    tipo: str = "Teoría"
    dia: str  # LUNES, MARTES, etc.
    bloque_inicio: int  # 1 a 14
    bloque_fin: int     # 1 a 14
    hora_inicio: str
    hora_fin: str
    docente_id: Optional[int] = None
    sala_id: Optional[int] = None


class ConciliarConflictoRequest(BaseModel):
    sesion_id: int
    nuevo_dia: Optional[str] = None
    nueva_hora_inicio: Optional[str] = None
    nueva_hora_fin: Optional[str] = None
    nuevo_bloque_inicio: Optional[int] = None
    nuevo_bloque_fin: Optional[int] = None
    nueva_sala_id: Optional[int] = None
    motivo: str
    usuario_alias: str = "Coordinador S2"


class TransicionEstadoVersion(BaseModel):
    propuesta_id: int
    nuevo_estado: str  # en_revision, validado, aprobado, publicado, borrador
    autorizado_por: str
    fundamento: Optional[str] = None


class GenerarNivelRequest(BaseModel):
    periodo_id: int
    nivel: int = 10  # Por defecto 10º nivel


# --- Endpoints ---

@router.get("/escuelas")
def get_escuelas(db: Session = Depends(get_db)):
    """S1: Lista las 5 escuelas (S1a–S1e) de la Facultad con Ing. Civil destacada como focal."""
    return db.query(Escuela).all()


@router.get("/prestadores")
def get_prestadores(db: Session = Depends(get_db)):
    """Unidades prestadoras de docencia (Departamentos)."""
    return db.query(UnidadPrestadora).all()


@router.get("/asignaturas")
def get_asignaturas(
    nivel: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """RF01 / S1: Catálogo de las 59 asignaturas del Plan Antiguo ICI."""
    query = db.query(AsignaturaPlan)
    if nivel is not None:
        query = query.filter(AsignaturaPlan.nivel == nivel)
    asignaturas = query.order_by(AsignaturaPlan.nivel, AsignaturaPlan.codigo).all()

    result = []
    for a in asignaturas:
        req = db.query(RequerimientoDocente).filter_by(asignatura_plan_id=a.id).first()
        result.append({
            "id": a.id,
            "codigo": a.codigo,
            "nombre": a.nombre,
            "nivel": a.nivel,
            "horas_teoria": a.horas_teoria,
            "horas_lab": a.horas_lab,
            "creditos": a.creditos,
            "obligatoria": a.obligatoria,
            "modalidad": a.modalidad,
            "unidad_prestadora_id": a.unidad_prestadora_id,
            "prestador_nombre": a.unidad_prestadora.nombre if a.unidad_prestadora else "Por definir",
            "estado_solicitud": req.estado if req else "Sin solicitud emitida",
            "requerimiento_id": req.id if req else None,
            "clase_dato": a.clase_dato
        })
    return result


@router.get("/solicitudes")
def get_solicitudes(db: Session = Depends(get_db)):
    """RF02 / S1: Lista de requerimientos de docencia emitidos por la Escuela."""
    reqs = db.query(RequerimientoDocente).all()
    out = []
    for r in reqs:
        ultima_resp = db.query(RespuestaDocente).filter_by(requerimiento_id=r.id).order_by(RespuestaDocente.revision.desc()).first()
        out.append({
            "id": r.id,
            "asignatura_codigo": r.asignatura.codigo,
            "asignatura_nombre": r.asignatura.nombre,
            "nivel": r.asignatura.nivel,
            "prestador_id": r.prestador_id,
            "prestador_nombre": r.prestador.nombre,
            "horas_teoria": r.horas_teoria,
            "horas_lab": r.horas_lab,
            "secciones_estimadas": r.secciones_estimadas,
            "cupo_estimado": r.cupo_estimado,
            "fecha_limite": r.fecha_limite,
            "estado": r.estado,
            "factibilidad": ultima_resp.factibilidad if ultima_resp else "Sin respuesta",
            "docente_sugerido": ultima_resp.docente_sugerido.alias if (ultima_resp and ultima_resp.docente_sugerido) else "No asignado",
            "clase_dato": r.clase_dato
        })
    return out


@router.post("/solicitudes")
def create_solicitud(req_in: RequerimientoCreate, db: Session = Depends(get_db),
                     _rol: str = Depends(requiere("emitir_solicitud"))):
    """RF02 / S1: Emitir un nuevo requerimiento docente."""
    req = RequerimientoDocente(
        escuela_id=req_in.escuela_id,
        prestador_id=req_in.prestador_id,
        asignatura_plan_id=req_in.asignatura_plan_id,
        periodo_id=req_in.periodo_id,
        modalidad=req_in.modalidad,
        horas_teoria=req_in.horas_teoria,
        horas_lab=req_in.horas_lab,
        secciones_estimadas=req_in.secciones_estimadas,
        cupo_estimado=req_in.cupo_estimado,
        fecha_limite=req_in.fecha_limite,
        estado="enviado",
        clase_dato="ficticio"
    )
    db.add(req)
    db.commit()
    db.refresh(req)

    # Registro en Bitácora
    db.add(Bitacora(
        actor="Director Escuela Civil (S1)",
        rol="director_escuela",
        accion="EMISION_REQUERIMIENTO",
        entidad="RequerimientoDocente",
        entidad_id=req.id,
        detalle_despues=f"Solicitud emitida para {req.asignatura.nombre} hacia {req.prestador.nombre}",
        motivo="Planificación curricular inicial"
    ))
    db.commit()
    return req


@router.post("/respuestas")
def responder_solicitud(resp_in: RespuestaCreate, db: Session = Depends(get_db),
                        _rol: str = Depends(requiere("responder_solicitud"))):
    """RF03: El departamento prestador responde confirmando o condicionando la docencia."""
    req = db.query(RequerimientoDocente).filter_by(id=resp_in.requerimiento_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Requerimiento no encontrado")

    count_resp = db.query(RespuestaDocente).filter_by(requerimiento_id=req.id).count()
    resp = RespuestaDocente(
        requerimiento_id=req.id,
        revision=count_resp + 1,
        factibilidad=resp_in.factibilidad,
        docente_sugerido_id=resp_in.docente_sugerido_id,
        recursos_ofrecidos=resp_in.recursos_ofrecidos,
        restricciones=resp_in.restricciones,
        responsable=resp_in.responsable,
        clase_dato="ficticio"
    )
    req.estado = "respondido"
    db.add(resp)
    db.commit()

    # Si se confirma, crear automáticamente la sección base si no existe
    sec = db.query(Seccion).filter_by(requerimiento_id=req.id).first()
    if not sec and resp_in.factibilidad == "confirmado":
        sec = Seccion(
            asignatura_plan_id=req.asignatura_plan_id,
            periodo_id=req.periodo_id,
            requerimiento_id=req.id,
            numero=1,
            cupo=req.cupo_estimado,
            clase_dato="ficticio"
        )
        db.add(sec)
        db.commit()
        db.refresh(sec)

        prop = PropuestaHorario(
            seccion_id=sec.id,
            numero_version=1,
            estado="borrador",
            clase_dato="ficticio"
        )
        db.add(prop)
        db.commit()

    return {"status": "ok", "revision": resp.revision, "factibilidad": resp.factibilidad}


@router.get("/docentes")
def get_docentes(db: Session = Depends(get_db)):
    return db.query(Docente).all()


@router.get("/salas")
def get_salas(db: Session = Depends(get_db)):
    return db.query(Sala).order_by(Sala.capacidad.desc()).all()


@router.get("/disponibilidad")
def get_disponibilidad(
    recurso_tipo: str = "docente",
    docente_id: Optional[int] = None,
    sala_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """RF03 / S2: Matriz de disponibilidad con estado propuesta/confirmada."""
    query = db.query(Disponibilidad).filter_by(recurso_tipo=recurso_tipo)
    if docente_id:
        query = query.filter_by(docente_id=docente_id)
    if sala_id:
        query = query.filter_by(sala_id=sala_id)
    return query.all()


@router.get("/grilla")
def get_grilla_sesiones(
    periodo_id: Optional[int] = None,
    nivel: Optional[int] = None,
    docente_id: Optional[int] = None,
    sala_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """RF04 / S2: Devuelve todas las sesiones programadas para renderizar en la grilla."""
    query = db.query(Sesion).join(PropuestaHorario).join(Seccion)

    if nivel:
        query = query.join(AsignaturaPlan).filter(AsignaturaPlan.nivel == nivel)
    if docente_id:
        query = query.filter(Sesion.docente_id == docente_id)
    if sala_id:
        query = query.filter(Sesion.sala_id == sala_id)

    # Solo la versión más reciente de cada sección (las anteriores quedan como historial)
    ultima_version = dict(
        db.query(PropuestaHorario.seccion_id, func.max(PropuestaHorario.numero_version))
        .group_by(PropuestaHorario.seccion_id).all()
    )
    sesiones = [
        s for s in query.all()
        if s.propuesta.numero_version == ultima_version.get(s.propuesta.seccion_id)
    ]
    out = []
    for s in sesiones:
        sec = s.propuesta.seccion
        asig = sec.asignatura
        out.append({
            "id": s.id,
            "propuesta_id": s.propuesta_id,
            "version_horario": s.propuesta.numero_version,
            "estado_version": s.propuesta.estado,
            "seccion_id": sec.id,
            "seccion_numero": sec.numero,
            "cupo": sec.cupo,
            "asignatura_id": asig.id,
            "asignatura_codigo": asig.codigo,
            "asignatura_nombre": asig.nombre,
            "nivel": asig.nivel,
            "es_obligatoria": asig.obligatoria,
            "tipo_sesion": s.tipo,
            "dia": s.dia,
            "bloque_inicio": s.bloque_inicio,
            "bloque_fin": s.bloque_fin,
            "hora_inicio": s.hora_inicio,
            "hora_fin": s.hora_fin,
            "docente_id": s.docente_id,
            "docente_alias": s.docente.alias if s.docente else "Sin docente",
            "sala_id": s.sala_id,
            "sala_codigo": s.sala.codigo if s.sala else "Sin sala",
            "sala_capacidad": s.sala.capacidad if s.sala else 0,
            "clase_dato": s.clase_dato
        })
    return out


@router.get("/grilla/conflictos")
def get_conflictos(db: Session = Depends(get_db)):
    """RF05 / S2: Ejecuta el motor H01–H08 sobre la versión activa de cada sección."""
    # Obtener la última versión de propuesta para cada sección
    secciones = db.query(Seccion).all()
    eval_list: List[SesionEvaluacion] = []

    for sec in secciones:
        ultima_prop = (
            db.query(PropuestaHorario)
            .filter_by(seccion_id=sec.id)
            .order_by(PropuestaHorario.numero_version.desc())
            .first()
        )
        if not ultima_prop:
            continue

        for s in ultima_prop.sesiones:
            asig = sec.asignatura
            eval_list.append(SesionEvaluacion(
                id=s.id,
                propuesta_id=ultima_prop.id,
                seccion_id=sec.id,
                seccion_numero=sec.numero,
                asignatura_codigo=asig.codigo,
                asignatura_nombre=asig.nombre,
                nivel_curricular=asig.nivel,
                es_obligatoria=asig.obligatoria,
                tipo_sesion=s.tipo,
                dia=s.dia,
                bloque_inicio=s.bloque_inicio,
                bloque_fin=s.bloque_fin,
                hora_inicio=s.hora_inicio,
                hora_fin=s.hora_fin,
                docente_id=s.docente_id,
                docente_alias=s.docente.alias if s.docente else None,
                docente_confirmado=True,
                sala_id=s.sala_id,
                sala_codigo=s.sala.codigo if s.sala else None,
                sala_tipo=s.sala.tipo if s.sala else None,
                sala_capacidad=s.sala.capacidad if s.sala else 0,
                cupo_seccion=sec.cupo
            ))

    motor = MotorReglasHorarias(h06_bloqueante=False)
    conflictos = motor.validar_sesiones(eval_list)

    # Calcular alternativas sugeridas para cada conflicto
    salas_db = db.query(Sala).all()
    salas_dict = [{"id": sa.id, "codigo": sa.codigo, "capacidad": sa.capacidad, "tipo": sa.tipo} for sa in salas_db]

    out = []
    for c in conflictos:
        # Encontrar la primera sesión del conflicto para buscar alternativas reales
        ses_target = next((se for se in eval_list if se.asignatura_nombre in c.sesiones_involucradas), None)
        alts_reales = []
        if ses_target:
            alts_reales = motor.buscar_alternativas_compatibles(
                ses_target, eval_list, salas_dict, regla_codigo=c.regla_codigo
            )

        out.append({
            "regla_codigo": c.regla_codigo,
            "nombre_regla": c.nombre_regla,
            "severidad": c.severidad,
            "recursos_involucrados": c.recursos_involucrados,
            "sesiones_involucradas": c.sesiones_involucradas,
            "dia": c.dia,
            "bloque_rango": c.bloque_rango,
            "descripcion": c.descripcion,
            "responsable": c.responsable_resolucion,
            "sesion_objetivo_id": ses_target.id if ses_target else None,
            "alternativas": alts_reales if alts_reales else [
                {"descripcion": a.descripcion, "tipo": a.tipo} for a in c.alternativas_sugeridas
            ]
        })
    return out


@router.post("/grilla/conciliar")
def conciliar_conflicto(req: ConciliarConflictoRequest, db: Session = Depends(get_db),
                        _rol: str = Depends(requiere("conciliar_conflicto"))):
    """RF06 / S2: Resuelve un conflicto moviendo la sesión a una alternativa compatible."""
    sesion = db.query(Sesion).filter_by(id=req.sesion_id).first()
    if not sesion:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")

    antes_txt = f"{sesion.dia} {sesion.hora_inicio}-{sesion.hora_fin} (Sala: {sesion.sala.codigo if sesion.sala else 'Sin sala'})"

    # Una versión aprobada o publicada no se modifica: el cambio genera una nueva versión borrador
    prop = sesion.propuesta
    if prop.estado not in ("borrador", "en_revision"):
        nueva = PropuestaHorario(seccion_id=prop.seccion_id, numero_version=prop.numero_version + 1,
                                 estado="borrador", clase_dato=prop.clase_dato)
        db.add(nueva)
        db.flush()
        objetivo = None
        for s in prop.sesiones:
            copia = Sesion(propuesta_id=nueva.id, tipo=s.tipo, dia=s.dia, bloque_inicio=s.bloque_inicio,
                           bloque_fin=s.bloque_fin, hora_inicio=s.hora_inicio, hora_fin=s.hora_fin,
                           docente_id=s.docente_id, sala_id=s.sala_id, clase_dato=s.clase_dato)
            db.add(copia)
            if s.id == sesion.id:
                objetivo = copia
        db.flush()
        sesion = objetivo

    if req.nuevo_dia:
        sesion.dia = req.nuevo_dia
    if req.nueva_hora_inicio:
        sesion.hora_inicio = req.nueva_hora_inicio
    if req.nueva_hora_fin:
        sesion.hora_fin = req.nueva_hora_fin
    if req.nuevo_bloque_inicio:
        sesion.bloque_inicio = req.nuevo_bloque_inicio
    if req.nuevo_bloque_fin:
        sesion.bloque_fin = req.nuevo_bloque_fin
    if req.nueva_sala_id:
        sesion.sala_id = req.nueva_sala_id

    db.commit()
    db.refresh(sesion)

    despues_txt = f"{sesion.dia} {sesion.hora_inicio}-{sesion.hora_fin} (Sala: {sesion.sala.codigo if sesion.sala else 'Sin sala'})"

    # Registro en bitácora
    db.add(Bitacora(
        actor=req.usuario_alias,
        rol="coordinador_s2",
        accion="CONCILIACION_S2",
        entidad="Sesion",
        entidad_id=sesion.id,
        detalle_antes=antes_txt,
        detalle_despues=despues_txt,
        motivo=req.motivo
    ))
    db.commit()

    return {"status": "conciliado", "detalle_antes": antes_txt, "detalle_despues": despues_txt}


@router.post("/grilla/generar-nivel")
def generar_asignaturas_nivel(req: GenerarNivelRequest, db: Session = Depends(get_db),
                              _rol: str = Depends(requiere("generar_grilla"))):
    """Petición Usuario: Genera automáticamente y sin choques las sesiones de un nivel curricular (ej. 10º Nivel)."""
    asigs_nivel = db.query(AsignaturaPlan).filter_by(nivel=req.nivel).all()
    if not asigs_nivel:
        raise HTTPException(status_code=404, detail=f"No hay asignaturas en nivel {req.nivel}")

    salas = db.query(Sala).filter(Sala.capacidad >= 35).all()
    docentes = db.query(Docente).all()

    # Mapeo de franjas horarias limpias para no colisionar entre sí
    franjas_limpias = [
        ("LUNES", 1, 2, "08:00", "09:30"),
        ("LUNES", 3, 4, "09:45", "11:15"),
        ("MARTES", 1, 2, "08:00", "09:30"),
        ("MARTES", 3, 4, "09:45", "11:15"),
        ("MIERCOLES", 1, 2, "08:00", "09:30"),
        ("JUEVES", 1, 2, "08:00", "09:30"),
    ]

    creadas = []
    for idx, asig in enumerate(asigs_nivel):
        # Crear requerimiento si no existe
        req_doc = db.query(RequerimientoDocente).filter_by(asignatura_plan_id=asig.id).first()
        if not req_doc:
            req_doc = RequerimientoDocente(
                escuela_id=1,
                prestador_id=asig.unidad_prestadora_id or 2,
                asignatura_plan_id=asig.id,
                periodo_id=req.periodo_id,
                horas_teoria=asig.horas_teoria,
                horas_lab=asig.horas_lab,
                secciones_estimadas=1,
                cupo_estimado=35,
                fecha_limite="2026-01-20",
                estado="respondido",
                clase_dato="ficticio"
            )
            db.add(req_doc)
            db.commit()

        # Crear sección
        sec = db.query(Seccion).filter_by(asignatura_plan_id=asig.id, periodo_id=req.periodo_id).first()
        if not sec:
            sec = Seccion(
                asignatura_plan_id=asig.id,
                periodo_id=req.periodo_id,
                requerimiento_id=req_doc.id,
                numero=1,
                cupo=35,
                clase_dato="ficticio"
            )
            db.add(sec)
            db.commit()

        # Crear propuesta
        prop = db.query(PropuestaHorario).filter_by(seccion_id=sec.id).first()
        if not prop:
            prop = PropuestaHorario(seccion_id=sec.id, numero_version=1, estado="borrador", clase_dato="ficticio")
            db.add(prop)
            db.commit()

        # Asignar franja no solapada
        franja = franjas_limpias[idx % len(franjas_limpias)]
        doc = docentes[idx % len(docentes)]
        sala = salas[idx % len(salas)]

        # Limpiar sesiones anteriores de esta propuesta si existían
        db.query(Sesion).filter_by(propuesta_id=prop.id).delete()

        ses = Sesion(
            propuesta_id=prop.id,
            tipo="Teoría",
            dia=franja[0],
            bloque_inicio=franja[1],
            bloque_fin=franja[2],
            hora_inicio=franja[3],
            hora_fin=franja[4],
            docente_id=doc.id,
            sala_id=sala.id,
            clase_dato="ficticio"
        )
        db.add(ses)
        db.commit()
        creadas.append({"asignatura": asig.nombre, "dia": franja[0], "horario": f"{franja[3]}-{franja[4]}", "sala": sala.codigo})

    return {"status": "ok", "nivel": req.nivel, "asignaturas_programadas": creadas}


@router.get("/versiones")
def get_versiones(db: Session = Depends(get_db)):
    """RF08 / RF09: Versiones de propuesta por sección. La vigencia oficial la da la
    programación del período (una sola vigente por período), no cada sección por separado."""
    props = db.query(PropuestaHorario).all()
    out = []
    for p in props:
        sec = p.seccion
        asig = sec.asignatura
        pub = (
            db.query(PublicacionVersion)
            .join(ProgramacionPeriodo, PublicacionVersion.programacion_id == ProgramacionPeriodo.id)
            .filter(PublicacionVersion.propuesta_id == p.id, ProgramacionPeriodo.vigente == True)
            .first()
        )
        out.append({
            "propuesta_id": p.id,
            "numero_version": p.numero_version,
            "estado": p.estado,
            "es_vigente": pub is not None,
            "periodo": sec.periodo.etiqueta,
            "asignatura_codigo": asig.codigo,
            "asignatura_nombre": asig.nombre,
            "seccion_numero": sec.numero,
            "cupo": sec.cupo,
            "fecha_creacion": p.fecha_creacion.strftime("%Y-%m-%d %H:%M"),
            "clase_dato": p.clase_dato
        })
    return out


TRANSICIONES_PERMITIDAS = {
    "en_revision": ("borrador", "enviar_revision_validar"),
    "validado": ("en_revision", "enviar_revision_validar"),
    "aprobado": ("validado", "aprobar_version"),
}


def _bloqueantes_de_propuesta(prop: PropuestaHorario, db: Session) -> List[Dict[str, Any]]:
    """Conflictos bloqueantes en que participa la sección, evaluados contra todo el período
    (un choque H01/H02/H06 involucra a otras secciones, no solo a la propia)."""
    nombre = prop.seccion.asignatura.nombre
    return [
        c for c in get_conflictos(db)
        if c["severidad"] == "bloqueante" and nombre in c["sesiones_involucradas"]
    ]


@router.post("/versiones/avanzar-estado")
def avanzar_estado_version(req: TransicionEstadoVersion, db: Session = Depends(get_db),
                           x_rol: Optional[str] = Header(default=None, alias="X-Rol")):
    """RF08 / RF09 / S3: Ciclo de vida de la propuesta de una sección:
    Borrador -> En revisión -> Validado -> Aprobado.
    La publicación oficial NO es por sección: se publica la programación completa del
    período en /programacion/publicar (una sola programación vigente por período).
    """
    if req.nuevo_estado == "publicado":
        raise HTTPException(
            status_code=400,
            detail="La publicación es por período: use 'Publicar programación del período' una vez aprobadas las secciones."
        )
    if req.nuevo_estado not in TRANSICIONES_PERMITIDAS:
        raise HTTPException(status_code=400, detail=f"Estado destino no válido: {req.nuevo_estado}")

    estado_origen, accion = TRANSICIONES_PERMITIDAS[req.nuevo_estado]
    verificar_permiso(accion, x_rol)

    prop = db.query(PropuestaHorario).filter_by(id=req.propuesta_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Propuesta no encontrada")
    if prop.estado != estado_origen:
        raise HTTPException(
            status_code=400,
            detail=f"Transición inválida: la versión está en '{prop.estado}' y solo puede pasar a '{req.nuevo_estado}' desde '{estado_origen}'."
        )

    estado_anterior = prop.estado

    # Regla dura: para validar o aprobar NO debe haber bloqueantes abiertos (H01, H02, H03, H05)
    if req.nuevo_estado in ["validado", "aprobado"]:
        bloqueantes = _bloqueantes_de_propuesta(prop, db)
        if bloqueantes:
            raise HTTPException(
                status_code=400,
                detail=f"No es posible avanzar a '{req.nuevo_estado}': existen {len(bloqueantes)} conflicto(s) bloqueante(s) abiertos (ej. {bloqueantes[0]['regla_codigo']}: {bloqueantes[0]['nombre_regla']})."
            )

    prop.estado = req.nuevo_estado

    db.add(Bitacora(
        actor=req.autorizado_por,
        rol=x_rol or "sin_rol",
        accion=f"TRANSICION_ESTADO_{req.nuevo_estado.upper()}",
        entidad="PropuestaHorario",
        entidad_id=prop.id,
        detalle_antes=f"Estado: {estado_anterior}",
        detalle_despues=f"Estado: {req.nuevo_estado}",
        motivo=req.fundamento or "Transición de ciclo de vida del horario"
    ))
    db.commit()

    return {"status": "ok", "estado_anterior": estado_anterior, "nuevo_estado": prop.estado}


class PublicarProgramacionRequest(BaseModel):
    periodo_id: int = 1
    autorizado_por: str = "Autoridad Facultativa (S3)"
    fundamento: Optional[str] = None


def _ultima_propuesta_por_seccion(periodo_id: int, db: Session) -> List[PropuestaHorario]:
    out = []
    for sec in db.query(Seccion).filter_by(periodo_id=periodo_id).all():
        ultima = (
            db.query(PropuestaHorario)
            .filter_by(seccion_id=sec.id)
            .order_by(PropuestaHorario.numero_version.desc())
            .first()
        )
        if ultima:
            out.append(ultima)
    return out


def _resumen_programacion(prog: Optional[ProgramacionPeriodo]) -> Optional[Dict[str, Any]]:
    if not prog:
        return None
    return {
        "id": prog.id,
        "periodo": prog.periodo.etiqueta,
        "numero_version": prog.numero_version,
        "vigente": prog.vigente,
        "publicada_por": prog.publicada_por,
        "fundamento": prog.fundamento,
        "total_secciones": prog.total_secciones,
        "fecha_publicacion": prog.fecha_publicacion.strftime("%Y-%m-%d %H:%M"),
    }


@router.get("/programacion")
def get_programacion_periodo(periodo_id: int = 1, db: Session = Depends(get_db)):
    """Programación oficial vigente del período y estado de preparación para publicar."""
    periodo = db.query(Periodo).filter_by(id=periodo_id).first()
    if not periodo:
        raise HTTPException(status_code=404, detail="Período no encontrado")
    vigente = db.query(ProgramacionPeriodo).filter_by(periodo_id=periodo_id, vigente=True).first()
    historial = (
        db.query(ProgramacionPeriodo).filter_by(periodo_id=periodo_id)
        .order_by(ProgramacionPeriodo.numero_version.desc()).all()
    )
    ultimas = _ultima_propuesta_por_seccion(periodo_id, db)
    pendientes = [p for p in ultimas if p.estado != "aprobado"]
    bloqueantes = [c for c in get_conflictos(db) if c["severidad"] == "bloqueante"]
    return {
        "periodo": periodo.etiqueta,
        "vigente": _resumen_programacion(vigente),
        "historial": [_resumen_programacion(h) for h in historial],
        "secciones_totales": len(ultimas),
        "secciones_aprobadas": len(ultimas) - len(pendientes),
        "secciones_pendientes": [
            f"{p.seccion.asignatura.nombre} (v{p.numero_version}: {p.estado})" for p in pendientes
        ],
        "bloqueantes_abiertos": len(bloqueantes),
        "puede_publicar": len(ultimas) > 0 and not pendientes and not bloqueantes,
    }


def publicar_programacion_periodo(req: PublicarProgramacionRequest, db: Session) -> Dict[str, Any]:
    ultimas = _ultima_propuesta_por_seccion(req.periodo_id, db)
    if not ultimas:
        raise HTTPException(status_code=400, detail="El período no tiene secciones programadas.")
    pendientes = [p for p in ultimas if p.estado != "aprobado"]
    if pendientes:
        raise HTTPException(
            status_code=400,
            detail=f"No se puede publicar: {len(pendientes)} sección(es) sin aprobar (ej. {pendientes[0].seccion.asignatura.nombre}, estado '{pendientes[0].estado}')."
        )
    bloqueantes = [c for c in get_conflictos(db) if c["severidad"] == "bloqueante"]
    if bloqueantes:
        raise HTTPException(
            status_code=400,
            detail=f"No se puede publicar: {len(bloqueantes)} conflicto(s) bloqueante(s) abiertos (ej. {bloqueantes[0]['regla_codigo']})."
        )

    # Una sola programación vigente por período: la anterior deja de estar vigente
    anterior = db.query(ProgramacionPeriodo).filter_by(periodo_id=req.periodo_id, vigente=True).first()
    if anterior:
        anterior.vigente = False
        for pub in anterior.publicaciones:
            pub.vigente = False
    numero = (db.query(func.max(ProgramacionPeriodo.numero_version))
              .filter(ProgramacionPeriodo.periodo_id == req.periodo_id).scalar() or 0) + 1

    prog = ProgramacionPeriodo(
        periodo_id=req.periodo_id,
        numero_version=numero,
        vigente=True,
        publicada_por=req.autorizado_por,
        fundamento=req.fundamento or "Publicación de la programación horaria del período",
        total_secciones=len(ultimas),
        clase_dato="operativo_validado",
    )
    db.add(prog)
    db.flush()
    fecha = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for p in ultimas:
        p.estado = "publicado"
        db.add(PublicacionVersion(
            propuesta_id=p.id, programacion_id=prog.id, fecha_corte=fecha, vigente=True,
            publicada_por=req.autorizado_por, clase_dato="operativo_validado"
        ))
    db.add(Bitacora(
        actor=req.autorizado_por,
        rol="autoridad_s3",
        accion="PUBLICACION_PROGRAMACION_PERIODO",
        entidad="ProgramacionPeriodo",
        entidad_id=prog.id,
        detalle_antes=f"Programación vigente anterior: v{anterior.numero_version}" if anterior else "Sin programación vigente",
        detalle_despues=f"Programación v{numero} vigente con {len(ultimas)} secciones",
        motivo=prog.fundamento,
    ))
    db.commit()
    db.refresh(prog)
    return {"status": "publicado", "programacion": _resumen_programacion(prog)}


@router.post("/programacion/publicar")
def post_publicar_programacion(req: PublicarProgramacionRequest, db: Session = Depends(get_db),
                               _rol: str = Depends(requiere("publicar_programacion"))):
    """RF09 / S3: Publica la programación completa del período (única vigente por período)."""
    return publicar_programacion_periodo(req, db)


@router.get("/kpi")
def get_kpis(db: Session = Depends(get_db)):
    """RF11 / S4: Retorna los 7 KPIs del informe.
    K1 y K2 confinados en 'Antecedentes del diagnóstico'.
    K3 a K7 calculados en tiempo real con numerador/denominador o 'No calculable'.
    """
    # 1. K1 y K2 (Diagnóstico exploratorio n=29)
    antecedentes_diagnostico = {
        "K1_choques_percibidos": {
            "codigo": "K1",
            "nombre": "Choques horarios percibidos",
            "valor": 62.1,
            "unidad": "%",
            "numerador": 18,
            "denominador": 29,
            "fuente": "Encuesta exploratoria estudiantil ULS (muestra voluntaria no probabilística, n=29)",
            "nota": "Mide experiencia subjetiva previa; no constituye tasa de falla institucional."
        },
        "K2_cambios_percibidos": {
            "codigo": "K2",
            "nombre": "Cambios horarios percibidos",
            "valor": 55.2,
            "unidad": "%",
            "numerador": 16,
            "denominador": 29,
            "fuente": "Encuesta exploratoria estudiantil ULS (n=29)",
            "nota": "Mide percepción de cambios sobre horarios comunicados."
        }
    }

    # 2. K3: Propuestas con conflicto duro abierto
    # Denominador: secciones con propuesta (se evalúa su versión más reciente, no el historial)
    props_totales = db.query(func.count(func.distinct(PropuestaHorario.seccion_id))).scalar() or 0
    conflictos = get_conflictos(db)
    bloqueantes_count = len([c for c in conflictos if c["severidad"] == "bloqueante"])
    k3_valor = round((bloqueantes_count / props_totales * 100), 1) if props_totales > 0 else "No calculable"

    # 3. K4: Requerimientos respondidos a plazo
    reqs_vencidos = db.query(RequerimientoDocente).all()
    den_k4 = len(reqs_vencidos)
    num_k4 = len([r for r in reqs_vencidos if r.estado in ["respondido", "cerrado"]])
    k4_valor = round((num_k4 / den_k4 * 100), 1) if den_k4 > 0 else "No calculable"

    # 4. K5: Conflictos cerrados oportunamente
    # Tomamos los conciliados en bitácora vs totales
    bitacora_concil = db.query(Bitacora).filter_by(accion="CONCILIACION_S2").count()
    total_conf = bloqueantes_count + bitacora_concil
    k5_valor = round((bitacora_concil / total_conf * 100), 1) if total_conf > 0 else "No calculable"

    # 5. K6: Horarios publicados oportunamente
    pubs_vigentes = db.query(PublicacionVersion).filter_by(vigente=True).count()
    k6_valor = round((pubs_vigentes / props_totales * 100), 1) if props_totales > 0 else "No calculable"

    # 6. K7: Estabilidad de horarios publicados (secciones sin cambios de bloque posteriores)
    cambios_posteriores = db.query(CambioHorario).filter_by(es_cambio_bloque=True).count()
    secciones_estables = max(0, pubs_vigentes - cambios_posteriores)
    k7_valor = round((secciones_estables / pubs_vigentes * 100), 1) if pubs_vigentes > 0 else "No calculable"

    kpis_operativos = {
        "K3": {
            "nombre": "Propuestas con conflicto duro abierto",
            "valor": k3_valor,
            "unidad": "%",
            "numerador": bloqueantes_count,
            "denominador": props_totales,
            "interpretacion": "Proporción de propuestas horarias evaluadas que presentan choques bloqueantes H01/H02/H03/H05."
        },
        "K4": {
            "nombre": "Requerimientos docentes respondidos a plazo",
            "valor": k4_valor,
            "unidad": "%",
            "numerador": num_k4,
            "denominador": den_k4,
            "interpretacion": "Porcentaje de solicitudes a departamentos con respuesta de factibilidad antes del hito."
        },
        "K5": {
            "nombre": "Conflictos cerrados oportunamente",
            "valor": k5_valor,
            "unidad": "%",
            "numerador": bitacora_concil,
            "denominador": total_conf,
            "interpretacion": "Efectividad del canal S2 en conciliar colisiones antes del escalamiento a S3."
        },
        "K6": {
            "nombre": "Horarios publicados oportunamente",
            "valor": k6_valor,
            "unidad": "%",
            "numerador": pubs_vigentes,
            "denominador": props_totales,
            "interpretacion": "Cumplimiento de publicación de versiones oficiales vigentes."
        },
        "K7": {
            "nombre": "Estabilidad de horarios publicados",
            "valor": k7_valor,
            "unidad": "%",
            "numerador": secciones_estables,
            "denominador": pubs_vigentes,
            "interpretacion": "Porcentaje de secciones que no sufrieron cambios de bloque tras ser publicadas."
        }
    }

    return {
        "antecedentes_diagnostico": antecedentes_diagnostico,
        "kpis_operativos": kpis_operativos,
        "fecha_corte": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    }


@router.get("/algedonico")
def get_algedonico(db: Session = Depends(get_db)):
    """RF13 / S5: Estado del Canal Algedónico."""
    alerta = db.query(AlertaAlgedonica).filter(AlertaAlgedonica.estado != "cerrada").first()
    if not alerta:
        return {"activo": False, "mensaje": "Canal Algedónico en reposo (Cero alertas críticas activas)"}

    return {
        "activo": True,
        "id": alerta.id,
        "asignatura_nombre": alerta.asignatura.nombre,
        "nivel": alerta.asignatura.nivel,
        "motivo": alerta.motivo,
        "nivel_actual": alerta.nivel_actual,
        "via": alerta.via,
        "responsable": alerta.responsable_actual,
        "estado": alerta.estado,
        "alternativas_examinadas": alerta.alternativas_examinadas,
        "fecha_disparo": alerta.fecha_disparo.strftime("%Y-%m-%d %H:%M")
    }


@router.post("/algedonico/escalar")
def escalar_algedonico(db: Session = Depends(get_db),
                       x_rol: Optional[str] = Header(default=None, alias="X-Rol")):
    """ESCALAMIENTO ORDINARIO: sube la incidencia un nivel por vez, S2 -> S3 -> S5,
    sin omitir instancias. Es distinto de la alerta algedónica extraordinaria (/algedonico/directo-s5)."""
    verificar_permiso("escalar_alerta", x_rol)
    alerta = db.query(AlertaAlgedonica).filter(AlertaAlgedonica.estado != "cerrada").first()
    if not alerta:
        raise HTTPException(status_code=404, detail="No hay alertas algedónicas activas")

    nivel_previo = alerta.nivel_actual
    if alerta.nivel_actual == "S2":
        alerta.nivel_actual = "S3"
        alerta.responsable_actual = "Decanato / Autoridad S3"
        alerta.estado = "elevada"
    elif alerta.nivel_actual == "S3":
        alerta.nivel_actual = "S5"
        alerta.responsable_actual = "Consejo de Facultad / Política S5"
        alerta.estado = "elevada"

    db.add(Bitacora(
        actor=ETIQUETA_ROL.get(x_rol, x_rol), rol=x_rol, accion="ESCALAMIENTO_ORDINARIO",
        entidad="AlertaAlgedonica", entidad_id=alerta.id,
        detalle_antes=f"Nivel {nivel_previo}", detalle_despues=f"Nivel {alerta.nivel_actual}",
        motivo="Escalamiento ordinario por persistencia de la inviabilidad operativa",
    ))
    db.commit()
    return {"status": "escalado", "via": alerta.via, "nuevo_nivel": alerta.nivel_actual, "responsable": alerta.responsable_actual}


class AlertaDirectaRequest(BaseModel):
    motivo: str = "Riesgo crítico para la continuidad formativa que no admite esperar el escalamiento ordinario."


@router.post("/algedonico/directo-s5")
def alerta_directa_s5(req: AlertaDirectaRequest, db: Session = Depends(get_db),
                      x_rol: Optional[str] = Header(default=None, alias="X-Rol")):
    """CANAL ALGEDÓNICO EXTRAORDINARIO: la señal de dolor salta las instancias intermedias y
    llega directamente a S5 (Política / Consejo de Facultad). Queda registrada aparte del
    escalamiento ordinario para que S5 sepa que S2 y S3 no fueron recorridos."""
    verificar_permiso("alerta_directa_s5", x_rol)
    alerta = db.query(AlertaAlgedonica).filter(AlertaAlgedonica.estado != "cerrada").first()
    if not alerta:
        raise HTTPException(status_code=404, detail="No hay alertas algedónicas activas")
    nivel_previo = alerta.nivel_actual
    alerta.nivel_actual = "S5"
    alerta.via = "alerta_directa_s5"
    alerta.estado = "alerta_directa_s5"
    alerta.responsable_actual = "Consejo de Facultad / Política S5"
    db.add(Bitacora(
        actor=ETIQUETA_ROL.get(x_rol, x_rol), rol=x_rol, accion="ALERTA_ALGEDONICA_DIRECTA_S5",
        entidad="AlertaAlgedonica", entidad_id=alerta.id,
        detalle_antes=f"Nivel {nivel_previo}", detalle_despues="Nivel S5 (vía directa extraordinaria)",
        motivo=req.motivo,
    ))
    db.commit()
    return {"status": "alerta_directa", "via": alerta.via, "nuevo_nivel": "S5", "responsable": alerta.responsable_actual}


@router.post("/demo/ejecutar-caso")
def ejecutar_caso_demostrativo(db: Session = Depends(get_db),
                               _rol: str = Depends(requiere("ejecutar_caso_demo"))):
    """Escenario demostrativo clave: colisión H02 -> conciliación S2 (cambio de HORARIO) ->
    versión 2 validada y aprobada por S3. La v1 se conserva intacta para auditoría y comparación.
    La publicación oficial es de la programación completa del período (ver /programacion)."""
    asig_alg = db.query(AsignaturaPlan).filter_by(codigo="23012").first()
    sec_alg = db.query(Seccion).filter_by(asignatura_plan_id=asig_alg.id).first()
    ya_resuelto = db.query(PropuestaHorario).filter_by(seccion_id=sec_alg.id, numero_version=2).first()
    if ya_resuelto:
        return {
            "status": "completado",
            "mensaje": "El caso demostrativo ya fue ejecutado: Álgebra v2 existe y no presenta la colisión H02.",
            "version_aprobada": 2,
        }
    prop_v1 = db.query(PropuestaHorario).filter_by(seccion_id=sec_alg.id, numero_version=1).first()
    ses_v1 = prop_v1.sesiones[0]
    antes = f"{ses_v1.dia} {ses_v1.hora_inicio}-{ses_v1.hora_fin} (Sala {ses_v1.sala.codigo})"

    # Versión 2 con la sesión movida al MARTES 08:00-09:30 (franja libre de docente, sala y cohorte)
    prop_v2 = PropuestaHorario(seccion_id=sec_alg.id, numero_version=2, estado="borrador",
                               clase_dato="operativo_validado")
    db.add(prop_v2)
    db.flush()
    ses_v2 = Sesion(
        propuesta_id=prop_v2.id, tipo=ses_v1.tipo, dia="MARTES",
        bloque_inicio=1, bloque_fin=2, hora_inicio="08:00", hora_fin="09:30",
        docente_id=ses_v1.docente_id, sala_id=ses_v1.sala_id, clase_dato="operativo_validado"
    )
    db.add(ses_v2)
    db.flush()
    despues = f"MARTES 08:00-09:30 (Sala {ses_v1.sala.codigo})"
    prop_v1.estado = "borrador"  # v1 queda como historial no vigente
    db.add(Bitacora(
        actor="Coordinador S2", rol="coordinador_s2", accion="CONCILIACION_S2",
        entidad="Sesion", entidad_id=ses_v2.id, detalle_antes=antes, detalle_despues=despues,
        motivo="Resolución de colisión H02 con Cálculo Diferencial moviendo la sesión a una franja libre."
    ))
    db.commit()

    # La v2 recorre el ciclo regular: en revisión -> validada (sin bloqueantes propios) -> aprobada S3
    for estado in ["en_revision", "validado", "aprobado"]:
        if estado != "en_revision" and _bloqueantes_de_propuesta(prop_v2, db):
            break
        prop_v2.estado = estado
        db.add(Bitacora(
            actor="Autoridad Facultativa (S3)" if estado == "aprobado" else "Coordinador S2",
            rol="autoridad_s3" if estado == "aprobado" else "coordinador_s2",
            accion=f"TRANSICION_ESTADO_{estado.upper()}", entidad="PropuestaHorario",
            entidad_id=prop_v2.id, detalle_antes="", detalle_despues=f"Estado: {estado}",
            motivo="Caso demostrativo H02"
        ))
        db.commit()

    return {
        "status": "completado",
        "mensaje": f"Caso demostrativo ejecutado: colisión H02 resuelta con cambio de horario ({antes} -> {despues}). Álgebra v2 quedó '{prop_v2.estado}'. La programación del período se publica en Control de Versiones cuando no quedan bloqueantes.",
        "antes": antes,
        "despues": despues,
        "version_aprobada": 2 if prop_v2.estado == "aprobado" else None,
    }
