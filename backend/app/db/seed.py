"""Database seed script for SIGHA.
Loads the complete official Plan Antiguo (59 subjects for ICI), 6 schools,
4 departments, classrooms, teachers, canonical ULS blocks, and demo scenarios.
Idempotent execution.
"""
from datetime import datetime, date
from app.db.database import engine, SessionLocal, Base
from app.db.models import (
    Escuela, Programa, PlanCurricular, AsignaturaPlan, UnidadPrestadora,
    Periodo, Hito, Docente, Sala, Disponibilidad, RequerimientoDocente,
    RespuestaDocente, Seccion, PropuestaHorario, Sesion, ReglaProgramacion,
    Usuario, Bitacora, PublicacionVersion, CambioHorario, AlertaAlgedonica,
    ImportacionLote, CombinacionCurricular
)
import bcrypt
from app.db.catalogo import leer_catalogo, conciliar, resolver_codigo, FUENTE as FUENTE_CATALOGO

# Unidad prestadora y obligatoriedad: NO están en la planilla; asignación simulada para la demo.
PRESTADOR_SIMULADO = {
    "Cálculo Diferencial": ("dept_cb", True),
    "Álgebra": ("dept_cb", True),
    "Química General": ("dept_cb", True),
    "Introducción a la Ingeniería Civil Industrial": ("dept_ind", True),
    "Taller de Estrategias de Aprendizaje para Ingenieros": ("dept_ind", True),
    "Cálculo Integral": ("dept_cb", True),
    "Álgebra Lineal": ("dept_cb", True),
    "Física Newtoniana para Ingenieros": ("dept_cb", True),
    "Filosofía de las Ciencias de la Ingeniería": ("dept_ind", True),
    "Cálculo Vectorial": ("dept_cb", True),
    "Ecuaciones Diferenciales": ("dept_cb", True),
    "Dibujo de Ingeniería": ("dept_mec", True),
    "Fundamentos de Programación y Computación": ("dept_comp", True),
    "Taller de Habilidades Comunicativas para Ingenieros": ("dept_ind", True),
    "Termodinámica": ("dept_mec", True),
    "Estadística Aplicada": ("dept_ind", True),
    "Electromagnetismo": ("dept_cb", True),
    "Mecánica Estática": ("dept_mec", True),
    "Taller de Creatividad": ("dept_ind", True),
    "Métodos Numéricos": ("dept_comp", True),
    "Ingeniería de Materiales": ("dept_mec", True),
    "Óptica y Ondas": ("dept_cb", True),
    "Mecánica de Sólidos": ("dept_mec", True),
    "Inglés para Ingenieros I": ("dept_ind", True),
    "Mecánica de Fluidos": ("dept_mec", True),
    "Fundamentos de la Economía": ("dept_ind", True),
    "Análisis Multivariante y Econometría": ("dept_ind", True),
    "Investigación de Operaciones": ("dept_ind", True),
    "Inglés para Ingenieros II": ("dept_ind", True),
    "Tecnologías de la Información": ("dept_comp", True),
    "Administración de Empresas": ("dept_ind", True),
    "Contabilidad General y de Costos": ("dept_ind", True),
    "Modelos Estocásticos y Simulación": ("dept_ind", True),
    "Marketing": ("dept_ind", True),
    "Inglés para Ingenieros III": ("dept_ind", True),
    "Ingeniería de Software": ("dept_comp", True),
    "Taller de Trabajo en Equipo": ("dept_ind", True),
    "Preparación y Evaluación de Proyectos": ("dept_ind", True),
    "Producción": ("dept_ind", True),
    "Gestión del Capital Humano": ("dept_ind", True),
    "Inglés para Ingenieros IV": ("dept_ind", True),
    "Teoría de Sistemas": ("dept_ind", True),
    "Taller de Innovación y Emprendimiento": ("dept_ind", True),
    "Evaluación Social de Proyectos": ("dept_ind", True),
    "Procesos Industriales": ("dept_ind", True),
    "Gestión Financiera": ("dept_ind", True),
    "Derecho Empresarial": ("dept_ind", True),
    "Sistemas de Información para la Gestión": ("dept_ind", True),
    "Taller de Liderazgo": ("dept_ind", True),
    "Gestión de Proyectos": ("dept_ind", True),
    "Gestión de la Producción": ("dept_ind", True),
    "Dirección Estratégica": ("dept_ind", True),
    "Prevención de Riesgos y Medio Ambiente": ("dept_ind", True),
    "Proyecto de Título I": ("dept_ind", True),
    "Electivo Especialidad I": ("dept_ind", False),
    "Electivo Especialidad II": ("dept_ind", False),
    "Proyecto de Título II": ("dept_ind", True),
    "Electivo Especialidad III": ("dept_ind", False),
    "Electivo Especialidad IV": ("dept_ind", False),
}


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=10)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # 1. Reglas de Programación H01 - H08
        if db.query(ReglaProgramacion).count() == 0:
            reglas = [
                ReglaProgramacion(codigo="H01", nombre="Colisión de docente", tipo="dura", severidad="bloqueante", ambito="Facultad", fuente="Informe Final 2026", activa=True, bloqueante_configurable=True, clase_dato="documental"),
                ReglaProgramacion(codigo="H02", nombre="Superposición de sala", tipo="dura", severidad="bloqueante", ambito="Facultad", fuente="Informe Final 2026", activa=True, bloqueante_configurable=True, clase_dato="documental"),
                ReglaProgramacion(codigo="H03", nombre="Incompatibilidad técnica de laboratorio", tipo="dura", severidad="bloqueante", ambito="Facultad", fuente="Informe Final 2026", activa=True, bloqueante_configurable=True, clase_dato="documental"),
                ReglaProgramacion(codigo="H04", nombre="Actividad fuera de franja autorizada", tipo="dura_condicionada", severidad="condicionada", ambito="Facultad", fuente="Informe Final 2026", activa=True, bloqueante_configurable=False, clase_dato="documental"),
                ReglaProgramacion(codigo="H05", nombre="Capacidad de aula insuficiente", tipo="dura", severidad="bloqueante", ambito="Facultad", fuente="Informe 3 (2026)", activa=True, bloqueante_configurable=False, clase_dato="documental"),
                ReglaProgramacion(codigo="H06", nombre="Tope de obligatorias de misma cohorte", tipo="condicionada", severidad="condicionada", ambito="Facultad", fuente="Informe Final 2026", activa=True, bloqueante_configurable=True, clase_dato="documental"),
                ReglaProgramacion(codigo="H07", nombre="Huecos excesivos y dispersión", tipo="blanda", severidad="advertencia", ambito="Facultad", fuente="Informe Final 2026", activa=True, bloqueante_configurable=False, clase_dato="documental"),
                ReglaProgramacion(codigo="H08", nombre="Preferencias docentes y estudiantiles", tipo="blanda", severidad="advertencia", ambito="Facultad", fuente="Informe Final 2026", activa=True, bloqueante_configurable=False, clase_dato="documental"),
            ]
            db.add_all(reglas)
            db.commit()

        # 2. Escuelas S1 de la Facultad de Ingeniería
        if db.query(Escuela).count() == 0:
            escuelas = [
                Escuela(nombre="Escuela de Ingeniería Civil", es_focal=True, director_alias="Director Escuela Civil (Focal)", clase_dato="documental"),
                Escuela(nombre="Escuela de Ingeniería de Minas y Mecánica", es_focal=False, director_alias="Director Minas y Mecánica", clase_dato="documental"),
                Escuela(nombre="Escuela de Ingeniería en Alimentos", es_focal=False, director_alias="Director Alimentos", clase_dato="documental"),
                Escuela(nombre="Escuela de Ingeniería en Construcción", es_focal=False, director_alias="Director Construcción", clase_dato="documental"),
                Escuela(nombre="Escuela de Arquitectura", es_focal=False, director_alias="Director Arquitectura", clase_dato="documental"),
            ]  # Cinco S1 (S1a–S1e) conforme al Informe 3 y a la rúbrica
            db.add_all(escuelas)
            db.commit()

        escuela_civil = db.query(Escuela).filter_by(es_focal=True).first()

        # 3. Programa e Plan Curricular
        if db.query(Programa).count() == 0:
            programa = Programa(
                escuela_id=escuela_civil.id,
                codigo="2501",
                denominacion="Ingeniería Civil Industrial",
                clase_dato="documental"
            )
            db.add(programa)
            db.commit()

            plan = PlanCurricular(
                programa_id=programa.id,
                nombre="Plan Antiguo (12 Semestres)",
                semestres=12,
                clase_dato="documental"
            )
            db.add(plan)
            db.commit()

        plan_ici = db.query(PlanCurricular).first()

        # 4. Departamentos Prestadores
        if db.query(UnidadPrestadora).count() == 0:
            prestadores = [
                UnidadPrestadora(nombre="Departamento de Ciencias Básicas", tipo="departamento", clase_dato="ficticio"),
                UnidadPrestadora(nombre="Departamento de Ingeniería Industrial", tipo="departamento", clase_dato="ficticio"),
                UnidadPrestadora(nombre="Departamento de Computación", tipo="departamento", clase_dato="ficticio"),
                UnidadPrestadora(nombre="Departamento de Mecánica y Materiales", tipo="departamento", clase_dato="ficticio"),
            ]
            db.add_all(prestadores)
            db.commit()

        dept_cb = db.query(UnidadPrestadora).filter_by(nombre="Departamento de Ciencias Básicas").first()
        dept_ind = db.query(UnidadPrestadora).filter_by(nombre="Departamento de Ingeniería Industrial").first()
        dept_comp = db.query(UnidadPrestadora).filter_by(nombre="Departamento de Computación").first()
        dept_mec = db.query(UnidadPrestadora).filter_by(nombre="Departamento de Mecánica y Materiales").first()

        # 5. Catálogo curricular maestro: 59 asignaturas desde la planilla (app/data/*.csv)
        if db.query(AsignaturaPlan).count() == 0:
            filas = leer_catalogo()
            reporte = conciliar(filas)
            if not reporte["valido"]:
                raise ValueError(f"Catálogo inválido, no se carga: {reporte['errores']}")
            deptos = {"dept_cb": dept_cb, "dept_ind": dept_ind, "dept_comp": dept_comp, "dept_mec": dept_mec}
            por_codigo = {}
            for f in filas:
                depto, oblig = PRESTADOR_SIMULADO[f.nombre]
                asig = AsignaturaPlan(
                    plan_id=plan_ici.id, codigo=f.codigo, nombre=f.nombre, nivel=f.nivel,
                    horas_teoria=f.horas_teoria, horas_lab=f.horas_lab, creditos=f.creditos,
                    regimen="Semestral", periodicidad=f.periodicidad,
                    requisito_original=f.requisito_original or None, requisito_nivel=f.requisito_nivel,
                    fuente=f"{FUENTE_CATALOGO}, fila {f.fila}",
                    obligatoria=oblig, obligatoria_origen="simulado",
                    modalidad="Presencial", unidad_prestadora_id=deptos[depto].id, prestador_origen="simulado",
                    clase_dato="documental",
                )
                db.add(asig)
                por_codigo[f.codigo] = asig
            db.flush()
            codigos = list(por_codigo)
            for f in filas:
                for lit in f.requisitos_codigo:
                    res, _ = resolver_codigo(lit, codigos)
                    por_codigo[f.codigo].prerrequisitos.append(por_codigo[res])
            db.add(ImportacionLote(
                tipo_entidad="asignaturas", fuente_archivo="catalogo_ici_plan_antiguo.csv",
                registros_procesados=reporte["filas"], registros_insertados=reporte["filas"],
                registros_con_error=0, estado="completado",
                resumen_resultado=(f"{reporte['filas']} filas; {reporte['anuales']} anuales; "
                                   f"{reporte['con_laboratorio']} con laboratorio; {reporte['con_requisito']} con requisito. "
                                   f"Transformaciones: {'; '.join(reporte['transformaciones'])}"),
                clase_dato="documental",
            ))
            db.commit()

        # 6. Período e Hitos
        if db.query(Periodo).count() == 0:
            periodo = Periodo(
                etiqueta="2026-1",
                fecha_inicio="2026-03-09",
                fecha_fin="2026-07-24",
                estado="en_planificacion",
                clase_dato="ficticio"
            )
            db.add(periodo)
            db.commit()

            hitos = [
                Hito(periodo_id=periodo.id, tipo="respuesta_docente", descripcion="Cierre de respuestas de unidades prestadoras", fecha_limite="2026-01-15", clase_dato="ficticio"),
                Hito(periodo_id=periodo.id, tipo="validacion_s2", descripcion="Cierre de conciliación de horarios en S2", fecha_limite="2026-01-30", clase_dato="ficticio"),
                Hito(periodo_id=periodo.id, tipo="publicacion", descripcion="Publicación oficial de horarios para estudiantes", fecha_limite="2026-02-15", clase_dato="ficticio"),
            ]
            db.add_all(hitos)
            db.commit()

        periodo_actual = db.query(Periodo).first()

        # 7. Docentes Ficticios
        if db.query(Docente).count() == 0:
            docentes = [
                Docente(alias="Docente 01 (Matemáticas)", prestador_id=dept_cb.id, jornada_horas=40, tipo_contrato="Completa", clase_dato="ficticio"),
                Docente(alias="Docente 02 (Álgebra)", prestador_id=dept_cb.id, jornada_horas=40, tipo_contrato="Completa", clase_dato="ficticio"),
                Docente(alias="Docente 03 (Física)", prestador_id=dept_cb.id, jornada_horas=40, tipo_contrato="Completa", clase_dato="ficticio"),
                Docente(alias="Docente 04 (Química)", prestador_id=dept_cb.id, jornada_horas=20, tipo_contrato="Parcial", clase_dato="ficticio"),
                Docente(alias="Docente 05 (Economía)", prestador_id=dept_ind.id, jornada_horas=40, tipo_contrato="Completa", clase_dato="ficticio"),
                Docente(alias="Docente 06 (Operaciones)", prestador_id=dept_ind.id, jornada_horas=40, tipo_contrato="Completa", clase_dato="ficticio"),
                Docente(alias="Docente 07 (Gestión)", prestador_id=dept_ind.id, jornada_horas=40, tipo_contrato="Completa", clase_dato="ficticio"),
                Docente(alias="Docente 08 (Finanzas)", prestador_id=dept_ind.id, jornada_horas=20, tipo_contrato="Parcial", clase_dato="ficticio"),
                Docente(alias="Docente 09 (Programación)", prestador_id=dept_comp.id, jornada_horas=40, tipo_contrato="Completa", clase_dato="ficticio"),
                Docente(alias="Docente 10 (Sistemas)", prestador_id=dept_comp.id, jornada_horas=12, tipo_contrato="Adjunto", clase_dato="ficticio"),
                Docente(alias="Docente 11 (Mecánica)", prestador_id=dept_mec.id, jornada_horas=40, tipo_contrato="Completa", clase_dato="ficticio"),
                Docente(alias="Docente 12 (Materiales)", prestador_id=dept_mec.id, jornada_horas=20, tipo_contrato="Parcial", clase_dato="ficticio"),
            ]
            db.add_all(docentes)
            db.commit()

        # 8. Salas con capacidades y equipamiento
        if db.query(Sala).count() == 0:
            salas = [
                Sala(codigo="AULA-MAGNA", tipo="Aula Magna", capacidad=90, equipamiento="Audio envolvente, 2 Proyectores, Climatización", clase_dato="ficticio"),
                Sala(codigo="CETEC-101", tipo="Aula Teórica", capacidad=45, equipamiento="Proyector multimedia, Pizarra acrílica", clase_dato="ficticio"),
                Sala(codigo="CETEC-102", tipo="Aula Teórica", capacidad=50, equipamiento="Proyector multimedia, Pizarra acrílica", clase_dato="ficticio"),
                Sala(codigo="CETEC-201", tipo="Aula Teórica", capacidad=30, equipamiento="Proyector, Pizarra acrílica (Capacidad reducida para H05)", clase_dato="ficticio"),
                Sala(codigo="CETEC-202", tipo="Aula Teórica", capacidad=35, equipamiento="Proyector multimedia, Pizarra", clase_dato="ficticio"),
                Sala(codigo="LAB-COMP-01", tipo="Laboratorio Computación", capacidad=30, equipamiento="30 PCs con software de simulación y desarrollo", clase_dato="ficticio"),
                Sala(codigo="LAB-COMP-02", tipo="Laboratorio Computación", capacidad=32, equipamiento="32 PCs con software estadístico", clase_dato="ficticio"),
                Sala(codigo="LAB-FISICA-01", tipo="Laboratorio Ciencias", capacidad=28, equipamiento="Mesas de trabajo experimental y sensores", clase_dato="ficticio"),
                Sala(codigo="LAB-IND-METODOS", tipo="Laboratorio Métodos", capacidad=25, equipamiento="Estaciones ergonómicas y cronometraje", clase_dato="ficticio"),
                Sala(codigo="TALLER-DIBUJO", tipo="Taller CAD", capacidad=30, equipamiento="Mesas de dibujo técnico y workstations CAD", clase_dato="ficticio"),
                Sala(codigo="SALA-POSTGRADO", tipo="Sala Seminarios", capacidad=20, equipamiento="Pantalla interactiva y videoconferencia", clase_dato="ficticio"),
            ]
            db.add_all(salas)
            db.commit()

        # 9. Disponibilidad Base para Docentes y Salas
        if db.query(Disponibilidad).count() == 0:
            todos_docentes = db.query(Docente).all()
            todas_salas = db.query(Sala).all()
            dias_semana = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES"]

            # Disponibilidad confirmada para salas (bloques 1 a 10 de lunes a viernes)
            for sala in todas_salas:
                for dia in dias_semana:
                    for bloque in range(1, 11):
                        db.add(Disponibilidad(
                            recurso_tipo="sala",
                            sala_id=sala.id,
                            dia=dia,
                            bloque_numero=bloque,
                            estado="confirmada",
                            confirmada_por="Administración de Campus",
                            confirmada_en=datetime.utcnow(),
                            clase_dato="ficticio"
                        ))

            # Disponibilidad para docentes
            for doc in todos_docentes:
                for dia in dias_semana:
                    for bloque in range(1, 9):
                        db.add(Disponibilidad(
                            recurso_tipo="docente",
                            docente_id=doc.id,
                            dia=dia,
                            bloque_numero=bloque,
                            estado="confirmada",
                            confirmada_por="Jefe de Departamento",
                            confirmada_en=datetime.utcnow(),
                            clase_dato="ficticio"
                        ))
            db.commit()

        # 10. Usuarios de prueba (cuentas ficticias para el modo autenticado; contraseñas con hash bcrypt)
        if db.query(Usuario).count() == 0:
            usuarios = [
                ("director_civil", "civil2026", "director_escuela", "Director Escuela Ing. Civil (S1)"),
                ("prestador_ciencias", "ciencias2026", "unidad_prestadora", "Jefe Depto. Ciencias Básicas"),
                ("prestador_industrial", "ind2026", "unidad_prestadora", "Jefe Depto. Ing. Industrial"),
                ("coordinador_s2", "coord2026", "coordinador_s2", "Coordinador Académico Transversal (S2)"),
                ("autoridad_s3", "decanato2026", "autoridad_s3", "Autoridad Facultativa (S3)"),
                ("politica_s5", "consejo2026", "politica_s5", "Consejo de Facultad (S5)"),
                ("auditor_s3_star", "auditor2026", "auditor_s3_star", "Auditor de Calidad Docente (S3*)"),
                ("estudiante_consulta", "consulta2026", "usuario_consulta", "Estudiante ICI (Consulta)"),
            ]
            for u, pw, rol, alias in usuarios:
                db.add(Usuario(username=u, password_hash=hash_password(pw), rol=rol,
                               alias_ficticio=alias, clase_dato="ficticio"))
            db.commit()

        # 11. Escenario demostrativo (datos sintéticos)
        if db.query(RequerimientoDocente).count() == 0:
            cod = lambda c: db.query(AsignaturaPlan).filter_by(codigo=c).first()
            asig_calc, asig_alg, asig_quim = cod("23011"), cod("23012"), cod("24013")
            asig_soft, asig_lider = cod("5081"), cod("5102")
            doc = lambda a: db.query(Docente).filter_by(alias=a).first()
            sala = lambda c: db.query(Sala).filter_by(codigo=c).first()

            def requerimiento(asig, prestador, cupo, plazo, estado):
                r = RequerimientoDocente(
                    escuela_id=escuela_civil.id, prestador_id=prestador.id, asignatura_plan_id=asig.id,
                    periodo_id=periodo_actual.id, horas_teoria=asig.horas_teoria, horas_lab=asig.horas_lab,
                    secciones_estimadas=1, cupo_estimado=cupo, fecha_limite=plazo, estado=estado,
                    clase_dato="ficticio")
                db.add(r)
                db.flush()
                return r

            def responder(req, docente, fecha):
                db.add(RespuestaDocente(
                    requerimiento_id=req.id, revision=1, factibilidad="confirmado", docente_sugerido_id=docente.id,
                    recursos_ofrecidos="Disponibilidad confirmada en la franja propuesta",
                    responsable="Jefe de Departamento", fecha_respuesta=fecha, clase_dato="ficticio"))

            # Plazos del escenario (fechas ficticias del período 2026-1)
            req_calc = requerimiento(asig_calc, dept_cb, 40, "2026-01-15", "respondido")
            responder(req_calc, doc("Docente 01 (Matemáticas)"), datetime(2026, 1, 12, 10, 0))
            req_alg = requerimiento(asig_alg, dept_cb, 40, "2026-01-15", "respondido")
            responder(req_alg, doc("Docente 02 (Álgebra)"), datetime(2026, 1, 14, 16, 0))
            req_soft = requerimiento(asig_soft, dept_comp, 35, "2026-01-15", "respondido")
            responder(req_soft, doc("Docente 09 (Programación)"), datetime(2026, 1, 18, 9, 0))  # respuesta tardía
            req_lid = requerimiento(asig_lider, dept_ind, 35, "2026-01-15", "respondido")
            responder(req_lid, doc("Docente 07 (Gestión)"), datetime(2026, 1, 15, 18, 0))
            # Química: sin respuesta válida y con el plazo vencido -> dispara la alerta algedónica automática
            requerimiento(asig_quim, dept_cb, 40, "2026-01-10", "enviado")
            db.commit()

            def seccion_con_sesion(asig, req, cupo, tipo, dia, b_ini, b_fin, h_ini, h_fin, docente, sala_obj):
                sec = Seccion(asignatura_plan_id=asig.id, periodo_id=periodo_actual.id, requerimiento_id=req.id,
                              numero=1, cupo=cupo, clase_dato="ficticio")
                db.add(sec)
                db.flush()
                prop = PropuestaHorario(seccion_id=sec.id, numero_version=1, estado="borrador", clase_dato="ficticio")
                db.add(prop)
                db.flush()
                db.add(Sesion(propuesta_id=prop.id, tipo=tipo, dia=dia, bloque_inicio=b_ini, bloque_fin=b_fin,
                              hora_inicio=h_ini, hora_fin=h_fin, docente_id=docente.id, sala_id=sala_obj.id,
                              clase_dato="ficticio"))

            # H02: Cálculo y Álgebra en la misma sala el lunes 08:00
            seccion_con_sesion(asig_calc, req_calc, 35, "Teoría", "LUNES", 1, 2, "08:00", "09:30",
                               doc("Docente 01 (Matemáticas)"), sala("CETEC-101"))
            seccion_con_sesion(asig_alg, req_alg, 35, "Teoría", "LUNES", 1, 2, "08:00", "09:30",
                               doc("Docente 02 (Álgebra)"), sala("CETEC-101"))
            # Avance mixto 8º/10º: Ingeniería de Software y Taller de Liderazgo en el mismo bloque y salas
            # distintas (H06). Taller de Liderazgo además ofrece 35 cupos en una sala de 30 (H05).
            seccion_con_sesion(asig_soft, req_soft, 30, "Teoría", "MARTES", 3, 4, "09:45", "11:15",
                               doc("Docente 09 (Programación)"), sala("CETEC-102"))
            seccion_con_sesion(asig_lider, req_lid, 35, "Taller", "MARTES", 3, 4, "09:45", "11:15",
                               doc("Docente 07 (Gestión)"), sala("CETEC-201"))
            db.add(CombinacionCurricular(
                nombre="Estudiante ficticio de avance mixto 8º/10º (Ingeniería de Software + Taller de Liderazgo)",
                codigos="5081,5102", periodo_id=periodo_actual.id, vigente=True, clase_dato="sintetico"))
            db.commit()

        print("Seed completado exitosamente.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
