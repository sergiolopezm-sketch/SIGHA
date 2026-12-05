"""SQLAlchemy 2 database models for SIGHA.
Incorporates optimistic concurrency, audit metadata and data classification on every entity.
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float, Table,
    CheckConstraint, UniqueConstraint, Index, text
)
from sqlalchemy.orm import relationship
from app.db.database import Base


# Associação Many-to-Many para Prerrequisitos de Asignaturas
prerrequisitos_tabla = Table(
    "asignatura_prerrequisito",
    Base.metadata,
    Column("asignatura_id", Integer, ForeignKey("asignatura_plan.id"), primary_key=True),
    Column("prerrequisito_id", Integer, ForeignKey("asignatura_plan.id"), primary_key=True),
    CheckConstraint("asignatura_id <> prerrequisito_id", name="ck_prerrequisito_no_propio"),
)


class AuditoriaBase:
    creado_en = Column(DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    creado_por = Column(String(100), default="sistema", nullable=False)
    version = Column(Integer, default=1, nullable=False)
    clase_dato = Column(String(50), default="ficticio", nullable=False)  # ficticio, documental, operativo_validado


class Escuela(Base, AuditoriaBase):
    __tablename__ = "escuela"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(200), nullable=False, unique=True)
    estado = Column(String(50), default="activa", nullable=False)
    vigencia = Column(Boolean, default=True, nullable=False)
    es_focal = Column(Boolean, default=False, nullable=False)
    director_alias = Column(String(100), nullable=True)

    programas = relationship("Programa", back_populates="escuela", cascade="all, delete-orphan")
    requerimientos = relationship("RequerimientoDocente", back_populates="escuela")


class Programa(Base, AuditoriaBase):
    __tablename__ = "programa"
    id = Column(Integer, primary_key=True, index=True)
    escuela_id = Column(Integer, ForeignKey("escuela.id"), nullable=False)
    codigo = Column(String(20), nullable=False)  # ej: "2501"
    denominacion = Column(String(200), nullable=False)  # ej: "Ingeniería Civil Industrial"
    vigencia = Column(Boolean, default=True, nullable=False)

    escuela = relationship("Escuela", back_populates="programas")
    planes = relationship("PlanCurricular", back_populates="programa", cascade="all, delete-orphan")


class PlanCurricular(Base, AuditoriaBase):
    __tablename__ = "plan_curricular"
    id = Column(Integer, primary_key=True, index=True)
    programa_id = Column(Integer, ForeignKey("programa.id"), nullable=False)
    nombre = Column(String(100), nullable=False)  # ej: "Plan Antiguo (12 Semestres)"
    semestres = Column(Integer, default=12, nullable=False)
    vigencia = Column(Boolean, default=True, nullable=False)

    programa = relationship("Programa", back_populates="planes")
    asignaturas = relationship("AsignaturaPlan", back_populates="plan", cascade="all, delete-orphan")


class UnidadPrestadora(Base, AuditoriaBase):
    __tablename__ = "unidad_prestadora"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(200), nullable=False, unique=True)
    tipo = Column(String(50), default="departamento", nullable=False)
    dependencia = Column(String(100), default="Facultad de Ingeniería", nullable=False)
    vigencia = Column(Boolean, default=True, nullable=False)

    docentes = relationship("Docente", back_populates="prestador")
    requerimientos = relationship("RequerimientoDocente", back_populates="prestador")
    asignaturas = relationship("AsignaturaPlan", back_populates="unidad_prestadora")


class AsignaturaPlan(Base, AuditoriaBase):
    __tablename__ = "asignatura_plan"
    __table_args__ = (
        UniqueConstraint("plan_id", "codigo", name="uq_asig_plan_codigo"),
        CheckConstraint("nivel BETWEEN 1 AND 12", name="ck_asig_nivel"),
        CheckConstraint("horas_teoria >= 0", name="ck_asig_horas_teoria"),
        CheckConstraint("horas_lab >= 0", name="ck_asig_horas_lab"),
        CheckConstraint("creditos >= 0", name="ck_asig_creditos"),
        CheckConstraint("periodicidad IN ('Anual', 'Semestral')", name="ck_asig_periodicidad"),
        CheckConstraint("requisito_nivel IS NULL OR requisito_nivel BETWEEN 1 AND 12", name="ck_asig_req_nivel"),
    )
    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("plan_curricular.id"), nullable=False)
    codigo = Column(String(20), nullable=False, index=True)
    nombre = Column(String(200), nullable=False)
    nivel = Column(Integer, nullable=False)  # 1 a 12
    horas_teoria = Column(Integer, default=4, nullable=False)
    horas_lab = Column(Integer, default=0, nullable=False)
    creditos = Column(Integer, default=6, nullable=False)
    obligatoria = Column(Boolean, default=True, nullable=False)
    modalidad = Column(String(50), default="Presencial", nullable=False)
    unidad_prestadora_id = Column(Integer, ForeignKey("unidad_prestadora.id"), nullable=True)
    # Campos de la planilla curricular (fuente documental)
    regimen = Column(String(20), default="Semestral", nullable=False)
    periodicidad = Column(String(20), default="Semestral", nullable=False)  # Anual / Semestral
    requisito_original = Column(String(100), nullable=True)  # texto literal de la celda
    requisito_nivel = Column(Integer, nullable=True)  # requisito por nivel (ej. "7º Nivel" -> 7)
    fuente = Column(String(200), nullable=True)  # archivo / hoja / fila
    # Atributos NO certificados por la planilla: se marcan como simulados
    obligatoria_origen = Column(String(20), default="simulado", nullable=False)
    prestador_origen = Column(String(20), default="simulado", nullable=False)

    plan = relationship("PlanCurricular", back_populates="asignaturas")
    unidad_prestadora = relationship("UnidadPrestadora", back_populates="asignaturas")
    requerimientos = relationship("RequerimientoDocente", back_populates="asignatura")
    secciones = relationship("Seccion", back_populates="asignatura")

    prerrequisitos = relationship(
        "AsignaturaPlan",
        secondary=prerrequisitos_tabla,
        primaryjoin=id == prerrequisitos_tabla.c.asignatura_id,
        secondaryjoin=id == prerrequisitos_tabla.c.prerrequisito_id,
        backref="requerida_por"
    )


class Periodo(Base, AuditoriaBase):
    __tablename__ = "periodo"
    id = Column(Integer, primary_key=True, index=True)
    etiqueta = Column(String(50), nullable=False, unique=True)  # "2026-1"
    fecha_inicio = Column(String(20), nullable=False)
    fecha_fin = Column(String(20), nullable=False)
    estado = Column(String(50), default="en_planificacion", nullable=False)  # en_planificacion, activo, cerrado

    hitos = relationship("Hito", back_populates="periodo", cascade="all, delete-orphan")
    requerimientos = relationship("RequerimientoDocente", back_populates="periodo")
    secciones = relationship("Seccion", back_populates="periodo")


class Hito(Base, AuditoriaBase):
    __tablename__ = "hito"
    id = Column(Integer, primary_key=True, index=True)
    periodo_id = Column(Integer, ForeignKey("periodo.id"), nullable=False)
    tipo = Column(String(100), nullable=False)  # "respuesta_docente", "validacion_s2", "publicacion"
    descripcion = Column(String(200), nullable=False)
    fecha_limite = Column(String(20), nullable=False)

    periodo = relationship("Periodo", back_populates="hitos")


class Docente(Base, AuditoriaBase):
    __tablename__ = "docente"
    __table_args__ = (CheckConstraint("jornada_horas >= 0", name="ck_docente_jornada"),)
    id = Column(Integer, primary_key=True, index=True)
    alias = Column(String(100), nullable=False, unique=True)  # ej: "Docente 01 (Cálculo)"
    prestador_id = Column(Integer, ForeignKey("unidad_prestadora.id"), nullable=False)
    jornada_horas = Column(Integer, default=40, nullable=False)
    tipo_contrato = Column(String(50), default="Completa", nullable=False)  # Completa, Parcial, Adjunto
    vigencia = Column(Boolean, default=True, nullable=False)

    prestador = relationship("UnidadPrestadora", back_populates="docentes")
    disponibilidades = relationship("Disponibilidad", back_populates="docente")
    sesiones = relationship("Sesion", back_populates="docente")


class Sala(Base, AuditoriaBase):
    __tablename__ = "sala"
    __table_args__ = (CheckConstraint("capacidad > 0", name="ck_sala_capacidad"),)
    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(50), nullable=False, unique=True)  # ej: "CETEC-201", "LAB-COMP-01"
    tipo = Column(String(50), default="Aula Teórica", nullable=False)  # Aula Teórica, Laboratorio Computación, Taller
    capacidad = Column(Integer, nullable=False)
    equipamiento = Column(String(200), default="Proyector multimedia, pizarra", nullable=False)
    vigencia = Column(Boolean, default=True, nullable=False)

    disponibilidades = relationship("Disponibilidad", back_populates="sala")
    sesiones = relationship("Sesion", back_populates="sala")


class Disponibilidad(Base, AuditoriaBase):
    __tablename__ = "disponibilidad"
    __table_args__ = (
        CheckConstraint("bloque_numero BETWEEN 1 AND 14", name="ck_disp_bloque"),
        CheckConstraint(
            "(recurso_tipo = 'docente' AND docente_id IS NOT NULL AND sala_id IS NULL) OR "
            "(recurso_tipo = 'sala' AND sala_id IS NOT NULL AND docente_id IS NULL)",
            name="ck_disp_recurso_exclusivo"),
        UniqueConstraint("recurso_tipo", "docente_id", "sala_id", "dia", "bloque_numero", name="uq_disponibilidad"),
    )
    id = Column(Integer, primary_key=True, index=True)
    recurso_tipo = Column(String(20), nullable=False)  # "docente" o "sala"
    docente_id = Column(Integer, ForeignKey("docente.id"), nullable=True)
    sala_id = Column(Integer, ForeignKey("sala.id"), nullable=True)
    dia = Column(String(20), nullable=False)  # "LUNES", "MARTES", etc.
    bloque_numero = Column(Integer, nullable=False)  # 1 a 14
    estado = Column(String(50), default="propuesta", nullable=False)  # "propuesta", "confirmada"
    preferencia = Column(String(50), default="disponible", nullable=False)  # disponible, no_disponible, preferencia_blanda
    confirmada_por = Column(String(100), nullable=True)
    confirmada_en = Column(DateTime, nullable=True)

    docente = relationship("Docente", back_populates="disponibilidades")
    sala = relationship("Sala", back_populates="disponibilidades")
    excepciones = relationship("ExcepcionDisponibilidad", back_populates="disponibilidad", cascade="all, delete-orphan")


class ExcepcionDisponibilidad(Base, AuditoriaBase):
    __tablename__ = "excepcion_disponibilidad"
    id = Column(Integer, primary_key=True, index=True)
    disponibilidad_id = Column(Integer, ForeignKey("disponibilidad.id"), nullable=False)
    fecha = Column(String(20), nullable=False)  # YYYY-MM-DD
    motivo = Column(String(200), nullable=False)
    tipo = Column(String(50), default="bloqueo_temporal", nullable=False)

    disponibilidad = relationship("Disponibilidad", back_populates="excepciones")


class RequerimientoDocente(Base, AuditoriaBase):
    __tablename__ = "requerimiento_docente"
    __table_args__ = (
        CheckConstraint("horas_teoria >= 0 AND horas_lab >= 0", name="ck_req_horas"),
        CheckConstraint("secciones_estimadas > 0", name="ck_req_secciones"),
        CheckConstraint("cupo_estimado >= 0", name="ck_req_cupo"),
    )
    id = Column(Integer, primary_key=True, index=True)
    escuela_id = Column(Integer, ForeignKey("escuela.id"), nullable=False)
    prestador_id = Column(Integer, ForeignKey("unidad_prestadora.id"), nullable=False)
    asignatura_plan_id = Column(Integer, ForeignKey("asignatura_plan.id"), nullable=False)
    periodo_id = Column(Integer, ForeignKey("periodo.id"), nullable=False)
    modalidad = Column(String(50), default="Presencial", nullable=False)
    horas_teoria = Column(Integer, default=4, nullable=False)
    horas_lab = Column(Integer, default=0, nullable=False)
    secciones_estimadas = Column(Integer, default=1, nullable=False)
    cupo_estimado = Column(Integer, default=35, nullable=False)
    fecha_limite = Column(String(20), nullable=False)
    estado = Column(String(50), default="pendiente", nullable=False)  # pendiente, enviado, respondido, cerrado

    escuela = relationship("Escuela", back_populates="requerimientos")
    prestador = relationship("UnidadPrestadora", back_populates="requerimientos")
    asignatura = relationship("AsignaturaPlan", back_populates="requerimientos")
    periodo = relationship("Periodo", back_populates="requerimientos")
    respuestas = relationship("RespuestaDocente", back_populates="requerimiento", cascade="all, delete-orphan")
    secciones = relationship("Seccion", back_populates="requerimiento")


class RespuestaDocente(Base, AuditoriaBase):
    __tablename__ = "respuesta_docente"
    __table_args__ = (
        UniqueConstraint("requerimiento_id", "revision", name="uq_resp_revision"),
        CheckConstraint("factibilidad IN ('confirmado', 'condicionado', 'no_factible')", name="ck_resp_factibilidad"),
        CheckConstraint("revision > 0", name="ck_resp_revision"),
    )
    id = Column(Integer, primary_key=True, index=True)
    requerimiento_id = Column(Integer, ForeignKey("requerimiento_docente.id"), nullable=False)
    revision = Column(Integer, default=1, nullable=False)
    factibilidad = Column(String(50), nullable=False)  # confirmado, condicionado, no_factible
    docente_sugerido_id = Column(Integer, ForeignKey("docente.id"), nullable=True)
    recursos_ofrecidos = Column(Text, nullable=True)
    restricciones = Column(Text, nullable=True)
    responsable = Column(String(100), nullable=False)
    fecha_respuesta = Column(DateTime, default=datetime.utcnow, nullable=False)

    requerimiento = relationship("RequerimientoDocente", back_populates="respuestas")
    docente_sugerido = relationship("Docente")


class Seccion(Base, AuditoriaBase):
    __tablename__ = "seccion"
    __table_args__ = (
        UniqueConstraint("asignatura_plan_id", "periodo_id", "numero", name="uq_seccion"),
        CheckConstraint("cupo >= 0", name="ck_seccion_cupo"),
        CheckConstraint("numero > 0", name="ck_seccion_numero"),
    )
    id = Column(Integer, primary_key=True, index=True)
    asignatura_plan_id = Column(Integer, ForeignKey("asignatura_plan.id"), nullable=False)
    periodo_id = Column(Integer, ForeignKey("periodo.id"), nullable=False)
    requerimiento_id = Column(Integer, ForeignKey("requerimiento_docente.id"), nullable=True)
    numero = Column(Integer, default=1, nullable=False)
    modalidad = Column(String(50), default="Presencial", nullable=False)
    cupo = Column(Integer, default=35, nullable=False)

    asignatura = relationship("AsignaturaPlan", back_populates="secciones")
    periodo = relationship("Periodo", back_populates="secciones")
    requerimiento = relationship("RequerimientoDocente", back_populates="secciones")
    propuestas = relationship("PropuestaHorario", back_populates="seccion", cascade="all, delete-orphan")


class PropuestaHorario(Base, AuditoriaBase):
    __tablename__ = "propuesta_horario"
    __table_args__ = (
        UniqueConstraint("seccion_id", "numero_version", name="uq_propuesta_version"),
        CheckConstraint("numero_version > 0", name="ck_propuesta_version"),
        CheckConstraint("estado IN ('borrador', 'en_revision', 'validado', 'aprobado', 'publicado')", name="ck_propuesta_estado"),
    )
    id = Column(Integer, primary_key=True, index=True)
    seccion_id = Column(Integer, ForeignKey("seccion.id"), nullable=False)
    numero_version = Column(Integer, default=1, nullable=False)
    estado = Column(String(50), default="borrador", nullable=False)  # borrador, en_revision, validado, aprobado, publicado
    fecha_creacion = Column(DateTime, default=datetime.utcnow, nullable=False)

    seccion = relationship("Seccion", back_populates="propuestas")
    sesiones = relationship("Sesion", back_populates="propuesta", cascade="all, delete-orphan")
    validaciones = relationship("ValidacionConflicto", back_populates="propuesta", cascade="all, delete-orphan")
    decisiones = relationship("DecisionHorario", back_populates="propuesta", cascade="all, delete-orphan")
    publicaciones = relationship("PublicacionVersion", back_populates="propuesta", cascade="all, delete-orphan")


class Sesion(Base, AuditoriaBase):
    __tablename__ = "sesion"
    __table_args__ = (
        CheckConstraint("bloque_inicio BETWEEN 1 AND 14 AND bloque_fin BETWEEN 1 AND 14", name="ck_sesion_bloques"),
        CheckConstraint("bloque_inicio <= bloque_fin", name="ck_sesion_orden_bloques"),
        CheckConstraint("hora_inicio < hora_fin", name="ck_sesion_horas"),
        CheckConstraint("dia IN ('LUNES', 'MARTES', 'MIERCOLES', 'JUEVES', 'VIERNES', 'SABADO')", name="ck_sesion_dia"),
        Index("ix_sesion_sala_dia", "sala_id", "dia"),
        Index("ix_sesion_docente_dia", "docente_id", "dia"),
    )
    id = Column(Integer, primary_key=True, index=True)
    propuesta_id = Column(Integer, ForeignKey("propuesta_horario.id"), nullable=False)
    tipo = Column(String(50), default="Teoría", nullable=False)  # Teoría, Laboratorio, Taller
    dia = Column(String(20), nullable=False)  # LUNES, MARTES, MIERCOLES, JUEVES, VIERNES, SABADO
    bloque_inicio = Column(Integer, nullable=False)  # 1 a 14
    bloque_fin = Column(Integer, nullable=False)     # 1 a 14
    hora_inicio = Column(String(10), nullable=False) # "08:00"
    hora_fin = Column(String(10), nullable=False)    # "09:30"
    docente_id = Column(Integer, ForeignKey("docente.id"), nullable=True)
    sala_id = Column(Integer, ForeignKey("sala.id"), nullable=True)

    propuesta = relationship("PropuestaHorario", back_populates="sesiones")
    docente = relationship("Docente", back_populates="sesiones")
    sala = relationship("Sala", back_populates="sesiones")


class ReglaProgramacion(Base, AuditoriaBase):
    __tablename__ = "regla_programacion"
    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(10), nullable=False, unique=True)  # H01 a H08
    nombre = Column(String(200), nullable=False)
    tipo = Column(String(50), nullable=False)  # dura, dura_condicionada, condicionada, blanda
    severidad = Column(String(50), nullable=False)  # bloqueante, condicionada, advertencia
    ambito = Column(String(100), default="Facultad", nullable=False)
    fuente = Column(String(200), default="Informe Final Optimizada 2026", nullable=False)
    activa = Column(Boolean, default=True, nullable=False)
    bloqueante_configurable = Column(Boolean, default=False, nullable=False)


class ValidacionConflicto(Base, AuditoriaBase):
    __tablename__ = "validacion_conflicto"
    id = Column(Integer, primary_key=True, index=True)
    propuesta_id = Column(Integer, ForeignKey("propuesta_horario.id"), nullable=False)
    regla_codigo = Column(String(10), nullable=False)  # H01 a H08
    severidad = Column(String(50), nullable=False)     # bloqueante, condicionada, advertencia
    recursos_involucrados = Column(String(200), nullable=False)
    sesiones_involucradas = Column(String(200), nullable=False)
    descripcion = Column(Text, nullable=False)
    estado = Column(String(50), default="abierto", nullable=False)  # abierto, en_conciliacion, resuelto, elevado_s3
    responsable = Column(String(100), default="Coordinador S2", nullable=False)
    fecha_deteccion = Column(DateTime, default=datetime.utcnow, nullable=False)
    # Persistencia para K5: identificador lógico estable, plazo, cierre tras revalidar
    clave_logica = Column(String(200), nullable=True, index=True)
    fecha_limite_resolucion = Column(DateTime, nullable=True)
    fecha_cierre = Column(DateTime, nullable=True)
    solucion = Column(Text, nullable=True)

    propuesta = relationship("PropuestaHorario", back_populates="validaciones")
    participantes = relationship("ConflictoSesion", back_populates="conflicto", cascade="all, delete-orphan")
    alternativas = relationship("AlternativaConflicto", back_populates="validacion", cascade="all, delete-orphan")


class ConflictoSesion(Base):
    """Tabla puente: sesiones (y por ende secciones) que participan en un conflicto."""
    __tablename__ = "conflicto_sesion"
    conflicto_id = Column(Integer, ForeignKey("validacion_conflicto.id"), primary_key=True)
    sesion_id = Column(Integer, ForeignKey("sesion.id"), primary_key=True)
    seccion_id = Column(Integer, ForeignKey("seccion.id"), nullable=False, index=True)

    conflicto = relationship("ValidacionConflicto", back_populates="participantes")


class CombinacionCurricular(Base, AuditoriaBase):
    """Conjunto de asignaturas que un perfil de avance (ej. avance mixto 8º/10º) debe cursar
    simultáneamente. Si dos de ellas coinciden en horario se detecta H06 aunque sean de niveles distintos."""
    __tablename__ = "combinacion_curricular"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(200), nullable=False)
    codigos = Column(String(200), nullable=False)  # códigos separados por coma
    periodo_id = Column(Integer, ForeignKey("periodo.id"), nullable=False)
    vigente = Column(Boolean, default=True, nullable=False)


class AlternativaConflicto(Base, AuditoriaBase):
    __tablename__ = "alternativa_conflicto"
    id = Column(Integer, primary_key=True, index=True)
    validacion_id = Column(Integer, ForeignKey("validacion_conflicto.id"), nullable=False)
    descripcion = Column(String(300), nullable=False)
    tipo = Column(String(50), nullable=False)  # cambio_sala, cambio_franja, ajuste_seccion
    factible = Column(Boolean, default=True, nullable=False)
    elegida = Column(Boolean, default=False, nullable=False)

    validacion = relationship("ValidacionConflicto", back_populates="alternativas")


class DecisionHorario(Base, AuditoriaBase):
    __tablename__ = "decision_horario"
    id = Column(Integer, primary_key=True, index=True)
    propuesta_id = Column(Integer, ForeignKey("propuesta_horario.id"), nullable=False)
    tipo = Column(String(50), nullable=False)  # resolucion_excepcion, aprobacion_formal, rechazo
    autoridad_alias = Column(String(100), nullable=False)
    rol_autoridad = Column(String(50), nullable=False)
    fundamento = Column(Text, nullable=False)
    alternativas_rechazadas = Column(Text, nullable=True)
    fecha_decision = Column(DateTime, default=datetime.utcnow, nullable=False)

    propuesta = relationship("PropuestaHorario", back_populates="decisiones")


class ProgramacionPeriodo(Base, AuditoriaBase):
    """Programación horaria oficial de un período completo (Informe 3: una sola vigente por período).
    Agrupa la versión publicada de cada sección del período bajo un único número de versión.
    """
    __tablename__ = "programacion_periodo"
    __table_args__ = (
        UniqueConstraint("periodo_id", "numero_version", name="uq_programacion_version"),
        Index("uq_periodo_vigente", "periodo_id", unique=True, sqlite_where=text("vigente = 1")),
    )
    id = Column(Integer, primary_key=True, index=True)
    periodo_id = Column(Integer, ForeignKey("periodo.id"), nullable=False, index=True)
    numero_version = Column(Integer, nullable=False)
    vigente = Column(Boolean, default=True, nullable=False)
    publicada_por = Column(String(100), nullable=False)
    fundamento = Column(Text, nullable=True)
    total_secciones = Column(Integer, default=0, nullable=False)
    fecha_publicacion = Column(DateTime, default=datetime.utcnow, nullable=False)

    periodo = relationship("Periodo")
    publicaciones = relationship("PublicacionVersion", back_populates="programacion")


class PublicacionVersion(Base, AuditoriaBase):
    __tablename__ = "publicacion_version"
    __table_args__ = (
        UniqueConstraint("programacion_id", "propuesta_id", name="uq_publicacion_propuesta"),
    )
    id = Column(Integer, primary_key=True, index=True)
    propuesta_id = Column(Integer, ForeignKey("propuesta_horario.id"), nullable=False)
    programacion_id = Column(Integer, ForeignKey("programacion_periodo.id"), nullable=True)
    fecha_corte = Column(String(30), nullable=False)
    vigente = Column(Boolean, default=True, nullable=False)
    publicada_por = Column(String(100), nullable=False)
    fecha_publicacion = Column(DateTime, default=datetime.utcnow, nullable=False)

    propuesta = relationship("PropuestaHorario", back_populates="publicaciones")
    programacion = relationship("ProgramacionPeriodo", back_populates="publicaciones")


class CambioHorario(Base, AuditoriaBase):
    __tablename__ = "cambio_horario"
    id = Column(Integer, primary_key=True, index=True)
    publicacion_origen_id = Column(Integer, ForeignKey("publicacion_version.id"), nullable=False)
    publicacion_destino_id = Column(Integer, ForeignKey("publicacion_version.id"), nullable=False)
    causa = Column(String(200), nullable=False)
    autorizado_por = Column(String(100), nullable=False)
    detalle_antes = Column(Text, nullable=False)
    detalle_despues = Column(Text, nullable=False)
    fecha_cambio = Column(DateTime, default=datetime.utcnow, nullable=False)
    es_cambio_bloque = Column(Boolean, default=True, nullable=False)  # Para K7
    seccion_id = Column(Integer, ForeignKey("seccion.id"), nullable=True, index=True)

    publicacion_origen = relationship("PublicacionVersion", foreign_keys=[publicacion_origen_id])
    publicacion_destino = relationship("PublicacionVersion", foreign_keys=[publicacion_destino_id])
    revisiones_s3 = relationship("RevisionS3Star", back_populates="cambio")


class AlertaAlgedonica(Base, AuditoriaBase):
    __tablename__ = "alerta_algedonica"
    id = Column(Integer, primary_key=True, index=True)
    asignatura_plan_id = Column(Integer, ForeignKey("asignatura_plan.id"), nullable=False)
    periodo_id = Column(Integer, ForeignKey("periodo.id"), nullable=False)
    hito_id = Column(Integer, ForeignKey("hito.id"), nullable=True)
    motivo = Column(String(300), nullable=False)
    estado = Column(String(50), default="abierta", nullable=False)  # abierta, elevada, recibida, en_gestion, cerrada
    nivel_actual = Column(String(10), default="S2", nullable=False)  # S2 -> S3 -> S5
    # escalamiento_ordinario (S2 -> S3 -> S5, sin saltar instancias) o
    # alerta_directa_s5 (canal algedónico extraordinario: llega directo a S5)
    via = Column(String(30), default="escalamiento_ordinario", nullable=False)
    alternativas_examinadas = Column(Text, nullable=True)
    decision_tomada = Column(Text, nullable=True)
    clave_logica = Column(String(200), nullable=True, index=True)  # evita alertas abiertas duplicadas
    regla_disparo = Column(String(200), nullable=True)
    requerimiento_id = Column(Integer, ForeignKey("requerimiento_docente.id"), nullable=True)
    fecha_recepcion = Column(DateTime, nullable=True)
    recibida_por = Column(String(100), nullable=True)
    motivo_cierre = Column(Text, nullable=True)
    responsable_actual = Column(String(100), default="Coordinador S2", nullable=False)
    fecha_disparo = Column(DateTime, default=datetime.utcnow, nullable=False)
    fecha_cierre = Column(DateTime, nullable=True)

    asignatura = relationship("AsignaturaPlan")
    periodo = relationship("Periodo")
    hito = relationship("Hito")


class RevisionS3Star(Base, AuditoriaBase):
    __tablename__ = "revision_s3_star"
    id = Column(Integer, primary_key=True, index=True)
    cambio_id = Column(Integer, ForeignKey("cambio_horario.id"), nullable=False)
    auditor_alias = Column(String(100), nullable=False)
    resultado = Column(String(50), nullable=False)  # conforme, observacion, no_conforme
    hallazgo = Column(Text, nullable=False)
    fecha_auditoria = Column(DateTime, default=datetime.utcnow, nullable=False)

    cambio = relationship("CambioHorario", back_populates="revisiones_s3")


class Usuario(Base, AuditoriaBase):
    __tablename__ = "usuario"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(200), nullable=False)
    rol = Column(String(50), nullable=False)
    alias_ficticio = Column(String(100), nullable=False)
    activo = Column(Boolean, default=True, nullable=False)


class Bitacora(Base):
    __tablename__ = "bitacora"
    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String(100), nullable=False)
    rol = Column(String(50), nullable=False)
    accion = Column(String(100), nullable=False)
    entidad = Column(String(100), nullable=False)
    entidad_id = Column(Integer, nullable=True)
    detalle_antes = Column(Text, nullable=True)
    detalle_despues = Column(Text, nullable=True)
    motivo = Column(Text, nullable=True)
    fecha = Column(DateTime, default=datetime.utcnow, nullable=False)


class ImportacionLote(Base, AuditoriaBase):
    __tablename__ = "importacion_lote"
    id = Column(Integer, primary_key=True, index=True)
    tipo_entidad = Column(String(100), nullable=False)  # asignaturas, docentes, salas, etc.
    fuente_archivo = Column(String(200), nullable=False)
    registros_procesados = Column(Integer, default=0, nullable=False)
    registros_insertados = Column(Integer, default=0, nullable=False)
    registros_con_error = Column(Integer, default=0, nullable=False)
    estado = Column(String(50), default="completado", nullable=False)
    resumen_resultado = Column(Text, nullable=True)
    errores_detalle = Column(Text, nullable=True)


class AvisoCambio(Base, AuditoriaBase):
    """Aviso interno de cambio de horario publicado, dirigido a usuarios de consulta."""
    __tablename__ = "aviso_cambio"
    id = Column(Integer, primary_key=True, index=True)
    programacion_id = Column(Integer, ForeignKey("programacion_periodo.id"), nullable=False)
    seccion_id = Column(Integer, ForeignKey("seccion.id"), nullable=False)
    destino = Column(String(50), default="usuarios_consulta", nullable=False)
    mensaje = Column(Text, nullable=False)
    fecha = Column(DateTime, default=datetime.utcnow, nullable=False)
