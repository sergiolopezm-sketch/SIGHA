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
    RevisionS3Star, Bitacora, ProgramacionPeriodo, Usuario, AvisoCambio, ConflictoSesion
)
from app.rules.engine import MotorReglasHorarias, SesionEvaluacion
from app.auth import rol_actual, emitir_token, verificar_contrasena, sesion_actual, modo_demo
from app import servicios

router = APIRouter(prefix="/api")


# --- Autorización por rol (Informe 3, Tabla 16) ---
# El rol efectivo lo determina app.auth.rol_actual: con sesión autenticada se toma del token;
# en modo demostración, del selector (cabecera X-Rol). El servidor verifica cada escritura.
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
    "recibir_cerrar_alerta": ["politica_s5"],
    "leer_bitacora": ["autoridad_s3", "auditor_s3_star", "politica_s5"],
}

ETIQUETA_ROL = {
    "director_escuela": "Director Escuela Ing. Civil (S1)",
    "unidad_prestadora": "Jefe Depto. Prestador",
    "coordinador_s2": "Coordinador Horario (S2)",
    "autoridad_s3": "Autoridad Facultativa (S3)",
    "politica_s5": "Consejo de Facultad (S5)",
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
    """Dependencia FastAPI que exige que el rol efectivo de la petición pueda ejecutar la acción."""
    def _dep(rol: Optional[str] = Depends(rol_actual)) -> str:
        return verificar_permiso(accion, rol)
    return _dep


@router.get("/permisos")
def get_permisos():
    """Matriz de permisos vigente por acción (para documentación y pruebas de rol)."""
    return {"acciones": PERMISOS_POR_ACCION, "roles": ETIQUETA_ROL, "modo_demo": modo_demo()}


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/auth/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """Acceso autenticado de prueba con cuentas ficticias (ver credenciales de demostración)."""
    u = db.query(Usuario).filter_by(username=req.username, activo=True).first()
    if not u or not verificar_contrasena(req.password, u.password_hash):
        db.add(Bitacora(actor=req.username[:100], rol="desconocido", accion="LOGIN_FALLIDO", entidad="Usuario",
                        motivo="Usuario o contraseña incorrectos"))
        db.commit()
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos.")
    db.add(Bitacora(actor=u.alias_ficticio, rol=u.rol, accion="LOGIN", entidad="Usuario", entidad_id=u.id,
                    motivo="Inicio de sesión de prueba"))
    db.commit()
    return {"token": emitir_token(u.username, u.rol, u.alias_ficticio), "username": u.username,
            "rol": u.rol, "alias": u.alias_ficticio}


@router.get("/auth/yo")
def quien_soy(sesion: Optional[dict] = Depends(sesion_actual), rol: Optional[str] = Depends(rol_actual)):
    return {"autenticado": sesion is not None, "username": sesion["sub"] if sesion else None,
            "alias": sesion["alias"] if sesion else None, "rol": rol, "modo_demo": modo_demo()}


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


@router.get("/periodos")
def get_periodos(db: Session = Depends(get_db)):
    return [{"id": p.id, "etiqueta": p.etiqueta} for p in db.query(Periodo).order_by(Periodo.id).all()]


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
            "regimen": a.regimen,
            "periodicidad": a.periodicidad,
            "requisito_original": a.requisito_original,
            "requisito_nivel": a.requisito_nivel,
            "prerrequisitos": [pr.codigo for pr in a.prerrequisitos],
            "fuente": a.fuente,
            "obligatoria_origen": a.obligatoria_origen,
            "prestador_origen": a.prestador_origen,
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

    # Revalidar el canal algedónico: una respuesta válida cierra automáticamente la alerta asociada
    servicios.evaluar_alertas(db)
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
    """RF05 / S2: Ejecuta el motor de reglas sobre la versión más reciente de cada sección.
    Cada alternativa propuesta se valida contra todas las reglas antes de ofrecerse."""
    motor, eval_list, conflictos = servicios.evaluar_programacion(db)
    salas_dict = [{"id": sa.id, "codigo": sa.codigo, "capacidad": sa.capacidad, "tipo": sa.tipo}
                  for sa in db.query(Sala).all()]
    por_id = {e.id: e for e in eval_list}
    out = []
    for c in conflictos:
        ses_target = por_id.get(c.sesiones_ids[-1]) if c.sesiones_ids else None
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
            "sesiones_ids": c.sesiones_ids,
            "secciones_ids": sorted({por_id[i].seccion_id for i in c.sesiones_ids if i in por_id}),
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

    servicios.sincronizar_conflictos(db)  # revalida: cierra los conflictos que ya no se detectan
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
            db.flush()
            # Generación automática de la demo: se registra la confirmación del prestador (fecha real)
            db.add(RespuestaDocente(
                requerimiento_id=req_doc.id, revision=1, factibilidad="confirmado",
                docente_sugerido_id=docentes[idx % len(docentes)].id,
                recursos_ofrecidos="Confirmación generada para el escenario de 10º nivel",
                responsable="Jefe de Departamento", fecha_respuesta=servicios.ahora(), clase_dato="ficticio"))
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
                           x_rol: Optional[str] = Depends(rol_actual)):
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

    if req.nuevo_estado == "aprobado":
        if not (req.fundamento and req.fundamento.strip()):
            raise HTTPException(status_code=400, detail="La aprobación requiere un fundamento (motivo de la autorización).")
        db.add(DecisionHorario(
            propuesta_id=prop.id, tipo="aprobacion_formal", autoridad_alias=req.autorizado_por,
            rol_autoridad=x_rol or "autoridad_s3", fundamento=req.fundamento.strip(),
            clase_dato="operativo_validado"))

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
    pendientes = [p for p in ultimas if p.estado not in ("aprobado", "publicado")]
    nuevas = [p for p in ultimas if p.estado == "aprobado"]
    bloqueantes = [c for c in get_conflictos(db) if c["severidad"] == "bloqueante"]
    return {
        "periodo": periodo.etiqueta,
        "vigente": _resumen_programacion(vigente),
        "historial": [_resumen_programacion(h) for h in historial],
        "secciones_totales": len(ultimas),
        "secciones_aprobadas": len(ultimas) - len(pendientes),
        "versiones_nuevas_aprobadas": len(nuevas),
        "secciones_pendientes": [
            f"{p.seccion.asignatura.nombre} (v{p.numero_version}: {p.estado})" for p in pendientes
        ],
        "bloqueantes_abiertos": len(bloqueantes),
        "puede_publicar": len(ultimas) > 0 and bool(nuevas) and not pendientes and not bloqueantes,
    }


def publicar_programacion_periodo(req: PublicarProgramacionRequest, db: Session) -> Dict[str, Any]:
    ultimas = _ultima_propuesta_por_seccion(req.periodo_id, db)
    if not ultimas:
        raise HTTPException(status_code=400, detail="El período no tiene secciones programadas.")
    pendientes = [p for p in ultimas if p.estado not in ("aprobado", "publicado")]
    if pendientes:
        raise HTTPException(
            status_code=400,
            detail=f"No se puede publicar: {len(pendientes)} sección(es) sin aprobar (ej. {pendientes[0].seccion.asignatura.nombre}, estado '{pendientes[0].estado}')."
        )
    if not any(p.estado == "aprobado" for p in ultimas):
        raise HTTPException(status_code=400,
                            detail="No hay versiones nuevas aprobadas: la programación vigente ya incluye todas las secciones.")
    # Revalidación dentro de la transacción de publicación (aunque las secciones se hayan aprobado antes)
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
        fecha_publicacion=servicios.ahora(),
        clase_dato="operativo_validado",
    )
    db.add(prog)
    db.flush()
    fecha = prog.fecha_publicacion.strftime("%Y-%m-%d")
    previas = {pub.propuesta.seccion_id: pub for pub in (anterior.publicaciones if anterior else [])}
    avisos = 0
    for p in ultimas:
        p.estado = "publicado"
        nueva = PublicacionVersion(
            propuesta_id=p.id, programacion_id=prog.id, fecha_corte=fecha, vigente=True,
            publicada_por=req.autorizado_por, clase_dato="operativo_validado"
        )
        db.add(nueva)
        db.flush()
        previa = previas.get(p.seccion_id)
        if previa and previa.propuesta_id != p.id:
            comp = servicios.comparar_propuestas(previa.propuesta, p)
            if not comp["diferencias"]:
                continue
            motivo = (db.query(Bitacora).filter(Bitacora.accion == "CONCILIACION_S2")
                      .order_by(Bitacora.id.desc()).first())
            resumen = "; ".join(f"{d['campo']}: {d['antes']} → {d['despues']}" for d in comp["diferencias"])
            db.add(CambioHorario(
                publicacion_origen_id=previa.id, publicacion_destino_id=nueva.id, seccion_id=p.seccion_id,
                causa=(motivo.motivo if motivo else "Cambio aprobado")[:200], autorizado_por=req.autorizado_por,
                detalle_antes=str(comp["antes"]), detalle_despues=str(comp["despues"]),
                fecha_cambio=prog.fecha_publicacion, es_cambio_bloque=comp["cambio_bloque"],
                clase_dato="operativo_validado"))
            db.add(AvisoCambio(
                programacion_id=prog.id, seccion_id=p.seccion_id, destino="usuarios_consulta",
                mensaje=(f"Cambio en {p.seccion.asignatura.codigo} {p.seccion.asignatura.nombre} "
                         f"(Sec. {p.seccion.numero}), programación v{numero}: {resumen}."),
                fecha=prog.fecha_publicacion, clase_dato="operativo_validado"))
            avisos += 1
    db.add(Bitacora(
        actor=req.autorizado_por,
        rol="autoridad_s3",
        accion="PUBLICACION_PROGRAMACION_PERIODO",
        entidad="ProgramacionPeriodo",
        entidad_id=prog.id,
        detalle_antes=f"Programación vigente anterior: v{anterior.numero_version}" if anterior else "Sin programación vigente",
        detalle_despues=f"Programación v{numero} vigente con {len(ultimas)} secciones; {avisos} aviso(s) de cambio",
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


ENCUESTA = {
    "fuente": "Encuesta exploratoria estudiantil ICI ULS, octubre 2026 (muestra voluntaria no probabilística, n = 29)",
    "nota": "Antecedente real del diagnóstico: mide experiencia percibida, no es tasa institucional. No se filtra por período.",
    "indicadores": [
        {"id": "K1", "nombre": "Choques horarios percibidos", "numerador": 18, "denominador": 29, "valor": 62.07},
        {"id": "K2", "nombre": "Cambios horarios percibidos", "numerador": 16, "denominador": 29, "valor": 55.17},
        {"id": "C1", "nombre": "Dificultades de cupos percibidas", "numerador": 19, "denominador": 29, "valor": 65.52},
    ],
}

UMBRALES = {
    "K3": {"frecuencia": "Cada validación", "umbral": "0 % al publicar", "actuacion": "S2 corrige; S3 no publica con bloqueos."},
    "K4": {"frecuencia": "Semanal / corte de plazo", "umbral": "100 %", "actuacion": "Escuela y prestador revisan vencidos."},
    "K5": {"frecuencia": "Diario / fecha límite", "umbral": "100 %", "actuacion": "S2 concilia; S3 trata excepción."},
    "K6": {"frecuencia": "Por hito", "umbral": "100 % exigible", "actuacion": "S3 verifica publicación o excepción."},
    "K7": {"frecuencia": "Por corte", "umbral": "Revisar todo cambio (sin umbral institucional)", "actuacion": "Escuela revisa aviso; S3* audita."},
}


def _parse_corte(corte: Optional[str]) -> datetime:
    if not corte:
        return servicios.ahora()
    try:
        return servicios.F.fin_del_dia(corte) if len(corte) == 10 else datetime.fromisoformat(corte)
    except ValueError:
        raise HTTPException(status_code=400, detail="Fecha de corte inválida (use AAAA-MM-DD).")


@router.get("/kpi")
def get_kpis(escuela_id: Optional[int] = None, periodo_id: Optional[int] = None, corte: Optional[str] = None,
             db: Session = Depends(get_db)):
    """RF11 / S4: Indicadores K3–K7 calculados desde los registros (fórmula v2), filtrados por
    escuela S1, período y fecha de corte. Denominador 0 => N/C con motivo (nunca 0 % artificial)."""
    if escuela_id and not db.query(Escuela).filter_by(id=escuela_id).first():
        raise HTTPException(status_code=404, detail="Escuela no encontrada")
    corte_dt = _parse_corte(corte)
    resultados = servicios.calcular_kpis(db, escuela_id, periodo_id, corte_dt)
    clase = "sintetico"
    kpis = []
    for r in resultados:
        kpis.append({
            "id": r.id, "nombre": r.nombre, "formula": r.formula, "numerador": r.numerador,
            "denominador": r.denominador, "valor": r.valor, "meta": r.meta, "sentido": r.sentido,
            "estado": r.estado, "motivo_nc": r.motivo_nc, "detalle": r.detalle, "clase_dato": clase,
            "corte": corte_dt.strftime("%Y-%m-%d %H:%M UTC"), "version_formula": servicios.F.VERSION_FORMULA,
            **UMBRALES[r.id],
        })
    return {
        "filtros": {"escuela_id": escuela_id, "periodo_id": periodo_id, "corte": corte_dt.strftime("%Y-%m-%d %H:%M UTC")},
        "diagnostico": ENCUESTA,
        "kpis": kpis,
        "complementarios": [
            {"id": "C2", "nombre": "Ocupación de cupos al corte", "estado": "nc",
             "motivo_nc": "Requiere inscritos y cupo al corte de una fuente autorizada (indicador futuro)."},
            {"id": "C3", "nombre": "Solicitudes estudiantiles resueltas a plazo", "estado": "nc",
             "motivo_nc": "Requiere el módulo de solicitudes estudiantiles (RF16, pendiente)."},
            {"id": "C4", "nombre": "Actas habilitantes cerradas", "estado": "nc",
             "motivo_nc": "Integración futura fuera del alcance transaccional actual."},
        ],
        "aviso": "Umbrales del piloto derivados de integridad o cumplimiento de plazos; no son metas oficiales ULS.",
    }


# --- Canal algedónico (RF13) ---

def _alerta_dict(a: AlertaAlgedonica) -> Dict[str, Any]:
    return {
        "activo": a.estado != "cerrada", "id": a.id, "asignatura_nombre": a.asignatura.nombre,
        "asignatura_codigo": a.asignatura.codigo, "nivel": a.asignatura.nivel, "periodo": a.periodo.etiqueta,
        "motivo": a.motivo, "regla_disparo": a.regla_disparo, "nivel_actual": a.nivel_actual, "via": a.via,
        "responsable": a.responsable_actual, "estado": a.estado,
        "alternativas_examinadas": a.alternativas_examinadas, "decision_tomada": a.decision_tomada,
        "fecha_disparo": a.fecha_disparo.strftime("%Y-%m-%d %H:%M"),
        "fecha_recepcion": a.fecha_recepcion.strftime("%Y-%m-%d %H:%M") if a.fecha_recepcion else None,
        "recibida_por": a.recibida_por,
        "fecha_cierre": a.fecha_cierre.strftime("%Y-%m-%d %H:%M") if a.fecha_cierre else None,
        "motivo_cierre": a.motivo_cierre,
    }


def _alerta_abierta(db: Session, alerta_id: Optional[int]) -> AlertaAlgedonica:
    servicios.evaluar_alertas(db)
    q = db.query(AlertaAlgedonica).filter(AlertaAlgedonica.estado != "cerrada")
    alerta = q.filter(AlertaAlgedonica.id == alerta_id).first() if alerta_id else q.order_by(AlertaAlgedonica.id).first()
    if not alerta:
        raise HTTPException(status_code=404, detail="No hay alertas algedónicas abiertas")
    return alerta


@router.get("/algedonico")
def get_algedonico(db: Session = Depends(get_db)):
    """RF13 / S5: evalúa la regla automática y devuelve el estado del canal (primera alerta abierta)."""
    servicios.evaluar_alertas(db)
    abiertas = db.query(AlertaAlgedonica).filter(AlertaAlgedonica.estado != "cerrada").order_by(AlertaAlgedonica.id).all()
    if not abiertas:
        return {"activo": False, "abiertas": 0, "mensaje": "Canal algedónico en reposo: no hay alertas abiertas."}
    return {**_alerta_dict(abiertas[0]), "abiertas": len(abiertas)}


@router.get("/algedonico/expedientes")
def get_expedientes(db: Session = Depends(get_db)):
    servicios.evaluar_alertas(db)
    return [_alerta_dict(a) for a in db.query(AlertaAlgedonica).order_by(AlertaAlgedonica.id.desc()).all()]


class AccionAlertaRequest(BaseModel):
    alerta_id: Optional[int] = None
    motivo: Optional[str] = None
    decision: Optional[str] = None


@router.post("/algedonico/escalar")
def escalar_algedonico(req: Optional[AccionAlertaRequest] = None, db: Session = Depends(get_db),
                       x_rol: Optional[str] = Depends(rol_actual)):
    """ESCALAMIENTO ORDINARIO: sube la incidencia un nivel por vez, S2 -> S3 -> S5, sin omitir instancias.
    Escalar no equivale a resolver. Es distinto de la alerta extraordinaria (/algedonico/directo-s5)."""
    verificar_permiso("escalar_alerta", x_rol)
    alerta = _alerta_abierta(db, req.alerta_id if req else None)
    nivel_previo = alerta.nivel_actual
    if alerta.nivel_actual == "S2":
        alerta.nivel_actual, alerta.responsable_actual, alerta.estado = "S3", "Decanato / Autoridad S3", "elevada"
    elif alerta.nivel_actual == "S3":
        alerta.nivel_actual, alerta.responsable_actual, alerta.estado = "S5", "Consejo de Facultad / Política S5", "elevada"
    else:
        raise HTTPException(status_code=400, detail="La alerta ya está en S5.")
    db.add(Bitacora(
        actor=ETIQUETA_ROL.get(x_rol, x_rol), rol=x_rol, accion="ESCALAMIENTO_ORDINARIO",
        entidad="AlertaAlgedonica", entidad_id=alerta.id,
        detalle_antes=f"Nivel {nivel_previo}", detalle_despues=f"Nivel {alerta.nivel_actual}",
        motivo=(req.motivo if req and req.motivo else "Persiste la inviabilidad operativa"),
    ))
    db.commit()
    return {"status": "escalado", "via": alerta.via, "nuevo_nivel": alerta.nivel_actual, "responsable": alerta.responsable_actual}


@router.post("/algedonico/directo-s5")
def alerta_directa_s5(req: Optional[AccionAlertaRequest] = None, db: Session = Depends(get_db),
                      x_rol: Optional[str] = Depends(rol_actual)):
    """CANAL EXTRAORDINARIO: la señal salta las instancias intermedias y llega directamente a S5."""
    verificar_permiso("alerta_directa_s5", x_rol)
    alerta = _alerta_abierta(db, req.alerta_id if req else None)
    nivel_previo = alerta.nivel_actual
    alerta.nivel_actual, alerta.via, alerta.estado = "S5", "alerta_directa_s5", "elevada"
    alerta.responsable_actual = "Consejo de Facultad / Política S5"
    db.add(Bitacora(
        actor=ETIQUETA_ROL.get(x_rol, x_rol), rol=x_rol, accion="ALERTA_ALGEDONICA_DIRECTA_S5",
        entidad="AlertaAlgedonica", entidad_id=alerta.id,
        detalle_antes=f"Nivel {nivel_previo}", detalle_despues="Nivel S5 (vía directa extraordinaria)",
        motivo=(req.motivo if req and req.motivo else "Riesgo crítico que no admite esperar el escalamiento ordinario."),
    ))
    db.commit()
    return {"status": "alerta_directa", "via": alerta.via, "nuevo_nivel": "S5", "responsable": alerta.responsable_actual}


@router.post("/algedonico/recibir")
def recibir_alerta(req: Optional[AccionAlertaRequest] = None, db: Session = Depends(get_db),
                   x_rol: Optional[str] = Depends(rol_actual)):
    """S5 acusa recibo de una alerta que llegó a su nivel (por cualquiera de las dos vías)."""
    verificar_permiso("recibir_cerrar_alerta", x_rol)
    alerta = _alerta_abierta(db, req.alerta_id if req else None)
    if alerta.nivel_actual != "S5":
        raise HTTPException(status_code=400, detail="S5 solo recibe alertas que llegaron a su nivel.")
    alerta.estado, alerta.fecha_recepcion = "en_gestion", servicios.ahora()
    alerta.recibida_por = ETIQUETA_ROL[x_rol]
    db.add(Bitacora(actor=ETIQUETA_ROL[x_rol], rol=x_rol, accion="ALERTA_RECIBIDA_S5", entidad="AlertaAlgedonica",
                    entidad_id=alerta.id, motivo="Acuse de recibo en S5"))
    db.commit()
    return _alerta_dict(alerta)


@router.post("/algedonico/cerrar")
def cerrar_alerta(req: AccionAlertaRequest, db: Session = Depends(get_db),
                  x_rol: Optional[str] = Depends(rol_actual)):
    """S5 registra la decisión y cierra el expediente. Requiere haberlo recibido y una decisión fundada."""
    verificar_permiso("recibir_cerrar_alerta", x_rol)
    alerta = _alerta_abierta(db, req.alerta_id)
    if not alerta.fecha_recepcion:
        raise HTTPException(status_code=400, detail="Primero S5 debe acusar recibo de la alerta.")
    if not (req.decision and req.decision.strip()):
        raise HTTPException(status_code=400, detail="El cierre requiere registrar la decisión tomada.")
    alerta.estado, alerta.fecha_cierre = "cerrada", servicios.ahora()
    alerta.decision_tomada = req.decision.strip()
    alerta.motivo_cierre = (req.motivo or "Decisión de S5").strip()
    db.add(Bitacora(actor=ETIQUETA_ROL[x_rol], rol=x_rol, accion="ALERTA_CERRADA_S5", entidad="AlertaAlgedonica",
                    entidad_id=alerta.id, detalle_despues=alerta.decision_tomada, motivo=alerta.motivo_cierre))
    db.commit()
    return _alerta_dict(alerta)


# --- Avisos de cambio y bitácora ---

@router.get("/avisos")
def get_avisos(db: Session = Depends(get_db)):
    """Avisos internos de cambios en la programación publicada (destino: usuarios de consulta)."""
    return [{"id": a.id, "mensaje": a.mensaje, "destino": a.destino, "fecha": a.fecha.strftime("%Y-%m-%d %H:%M")}
            for a in db.query(AvisoCambio).order_by(AvisoCambio.id.desc()).all()]


@router.get("/bitacora")
def get_bitacora(limite: int = 100, db: Session = Depends(get_db),
                 _rol: str = Depends(requiere("leer_bitacora"))):
    """Bitácora append-only (actor, rol, acción, fecha). Lectura para S3, S3* y S5."""
    return [{"id": b.id, "fecha": b.fecha.strftime("%Y-%m-%d %H:%M"), "actor": b.actor, "rol": b.rol,
             "accion": b.accion, "entidad": b.entidad, "entidad_id": b.entidad_id, "antes": b.detalle_antes,
             "despues": b.detalle_despues, "motivo": b.motivo}
            for b in db.query(Bitacora).order_by(Bitacora.id.desc()).limit(min(limite, 500)).all()]


@router.get("/versiones/{propuesta_id}/comparar")
def comparar_version(propuesta_id: int, db: Session = Depends(get_db)):
    """RF10: compara una versión con la anterior de la misma sección (día, bloque, docente, sala, cupo),
    con el motivo del cambio y la autorización registrada."""
    prop = db.query(PropuestaHorario).filter_by(id=propuesta_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Propuesta no encontrada")
    anterior = (db.query(PropuestaHorario)
                .filter(PropuestaHorario.seccion_id == prop.seccion_id,
                        PropuestaHorario.numero_version < prop.numero_version)
                .order_by(PropuestaHorario.numero_version.desc()).first())
    if not anterior:
        raise HTTPException(status_code=404, detail="La versión no tiene una versión anterior con la cual compararse.")
    comp = servicios.comparar_propuestas(anterior, prop)
    sesiones_ids = [s.id for s in prop.sesiones] + [s.id for s in anterior.sesiones]
    motivos = (db.query(Bitacora).filter(Bitacora.accion == "CONCILIACION_S2", Bitacora.entidad_id.in_(sesiones_ids))
               .order_by(Bitacora.id).all())
    decision = (db.query(DecisionHorario).filter_by(propuesta_id=prop.id)
                .order_by(DecisionHorario.id.desc()).first())
    return {
        "asignatura": f"{prop.seccion.asignatura.codigo} {prop.seccion.asignatura.nombre}",
        "seccion": prop.seccion.numero,
        "version_anterior": {"numero": anterior.numero_version, "estado": anterior.estado},
        "version_nueva": {"numero": prop.numero_version, "estado": prop.estado},
        **comp,
        "motivo": [{"fecha": m.fecha.strftime("%Y-%m-%d %H:%M"), "actor": m.actor, "motivo": m.motivo} for m in motivos],
        "autorizacion": ({"autoridad": decision.autoridad_alias, "rol": decision.rol_autoridad,
                          "fundamento": decision.fundamento,
                          "fecha": decision.fecha_decision.strftime("%Y-%m-%d %H:%M")} if decision else None),
    }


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
        if estado == "aprobado":
            db.add(DecisionHorario(
                propuesta_id=prop_v2.id, tipo="aprobacion_formal", autoridad_alias="Autoridad Facultativa (S3)",
                rol_autoridad="autoridad_s3",
                fundamento="Se aprueba el traslado de Álgebra al martes 08:00: elimina la colisión H02 sin generar nuevos bloqueos.",
                clase_dato="operativo_validado"
        ))
        db.commit()

    servicios.sincronizar_conflictos(db)
    return {
        "status": "completado",
        "mensaje": f"Caso demostrativo ejecutado: colisión H02 resuelta con cambio de horario ({antes} -> {despues}). Álgebra v2 quedó '{prop_v2.estado}'. La programación del período se publica en Control de Versiones cuando no quedan bloqueantes.",
        "antes": antes,
        "despues": despues,
        "version_aprobada": 2 if prop_v2.estado == "aprobado" else None,
    }
