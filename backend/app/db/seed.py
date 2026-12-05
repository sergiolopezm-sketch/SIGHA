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
    Usuario, Bitacora, PublicacionVersion, CambioHorario, AlertaAlgedonica
)
import bcrypt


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

        # 5. Las 59 Asignaturas Documentales del Plan Antiguo ICI
        if db.query(AsignaturaPlan).count() == 0:
            # Lista de 59 asignaturas agrupadas por nivel (malla oficial)
            asignaturas_data = [
                # 1 Semestre
                ("23011", "Cálculo Diferencial", 1, 6, 0, 10, dept_cb.id, True),
                ("23012", "Álgebra", 1, 6, 0, 8, dept_cb.id, True),
                ("24013", "Química General", 1, 6, 0, 8, dept_cb.id, True),
                ("25014", "Introducción a la Ingeniería Civil Industrial", 1, 4, 0, 6, dept_ind.id, True),
                ("25015", "Taller de Estrategias de Aprendizaje para Ingenieros", 1, 2, 2, 4, dept_ind.id, True),
                # 2 Semestre
                ("23021", "Cálculo Integral", 2, 6, 0, 10, dept_cb.id, True),
                ("23022", "Álgebra Lineal", 2, 6, 0, 8, dept_cb.id, True),
                ("24023", "Física Newtoniana para Ingenieros", 2, 4, 2, 8, dept_cb.id, True),
                ("25024", "Filosofía de las Ciencias de la Ingeniería", 2, 4, 0, 6, dept_ind.id, True),
                # 3 Semestre
                ("23031", "Cálculo Vectorial", 3, 6, 0, 8, dept_cb.id, True),
                ("23032", "Ecuaciones Diferenciales", 3, 6, 0, 8, dept_cb.id, True),
                ("25033", "Dibujo de Ingeniería", 3, 2, 4, 6, dept_mec.id, True),
                ("25034", "Fundamentos de Programación y Computación", 3, 2, 4, 6, dept_comp.id, True),
                ("25035", "Taller de Habilidades Comunicativas para Ingenieros", 3, 2, 2, 4, dept_ind.id, True),
                # 4 Semestre
                ("25041", "Termodinámica", 4, 4, 2, 8, dept_mec.id, True),
                ("25042", "Estadística Aplicada", 4, 4, 2, 8, dept_ind.id, True),
                ("24043", "Electromagnetismo", 4, 4, 2, 8, dept_cb.id, True),
                ("25044", "Mecánica Estática", 4, 4, 0, 6, dept_mec.id, True),
                ("25045", "Taller de Creatividad", 4, 2, 2, 4, dept_ind.id, True),
                # 5 Semestre
                ("25051", "Métodos Numéricos", 5, 4, 2, 6, dept_comp.id, True),
                ("25052", "Ingeniería de Materiales", 5, 4, 2, 6, dept_mec.id, True),
                ("24053", "Óptica y Ondas", 5, 4, 2, 6, dept_cb.id, True),
                ("25054", "Mecánica de Sólidos", 5, 4, 0, 6, dept_mec.id, True),
                ("25055", "Inglés para Ingenieros I", 5, 2, 2, 4, dept_ind.id, True),
                # 6 Semestre
                ("25061", "Mecánica de Fluidos", 6, 4, 2, 6, dept_mec.id, True),
                ("25062", "Fundamentos de la Economía", 6, 4, 0, 6, dept_ind.id, True),
                ("25063", "Análisis Multivariante y Econometría", 6, 4, 2, 6, dept_ind.id, True),
                ("25064", "Investigación de Operaciones", 6, 4, 2, 8, dept_ind.id, True),
                ("25065", "Inglés para Ingenieros II", 6, 2, 2, 4, dept_ind.id, True),
                # 7 Semestre
                ("25071", "Tecnologías de la Información", 7, 4, 2, 6, dept_comp.id, True),
                ("25072", "Administración de Empresas", 7, 4, 0, 6, dept_ind.id, True),
                ("25073", "Contabilidad General y de Costos", 7, 4, 2, 6, dept_ind.id, True),
                ("25074", "Modelos Estocásticos y Simulación", 7, 4, 2, 6, dept_ind.id, True),
                ("25075", "Marketing", 7, 4, 0, 6, dept_ind.id, True),
                ("25076", "Inglés para Ingenieros III", 7, 2, 2, 4, dept_ind.id, True),
                # 8 Semestre
                ("5081", "Ingeniería de Software", 8, 4, 2, 6, dept_comp.id, True),
                ("25082", "Taller de Trabajo en Equipo", 8, 2, 2, 4, dept_ind.id, True),
                ("25083", "Preparación y Evaluación de Proyectos", 8, 4, 2, 6, dept_ind.id, True),
                ("25084", "Producción", 8, 4, 2, 6, dept_ind.id, True),
                ("25085", "Gestión del Capital Humano", 8, 4, 0, 6, dept_ind.id, True),
                ("25086", "Inglés para Ingenieros IV", 8, 2, 2, 4, dept_ind.id, True),
                # 9 Semestre
                ("25091", "Teoría de Sistemas", 9, 4, 0, 6, dept_ind.id, True),
                ("25092", "Taller de Innovación y Emprendimiento", 9, 2, 2, 4, dept_ind.id, True),
                ("25093", "Evaluación Social de Proyectos", 9, 4, 0, 6, dept_ind.id, True),
                ("25094", "Procesos Industriales", 9, 4, 2, 6, dept_ind.id, True),
                ("25095", "Gestión Financiera", 9, 4, 0, 6, dept_ind.id, True),
                ("25096", "Derecho Empresarial", 9, 4, 0, 6, dept_ind.id, True),
                # 10 Semestre
                ("25101", "Sistemas de Información para la Gestión", 10, 4, 2, 6, dept_ind.id, True),
                ("5102", "Taller de Liderazgo", 10, 2, 2, 4, dept_ind.id, True),
                ("25103", "Gestión de Proyectos", 10, 4, 2, 6, dept_ind.id, True),
                ("25104", "Gestión de la Producción", 10, 4, 2, 6, dept_ind.id, True),
                ("25105", "Dirección Estratégica", 10, 4, 0, 6, dept_ind.id, True),
                ("25106", "Prevención de Riesgos y Medio Ambiente", 10, 4, 0, 6, dept_ind.id, True),
                # 11 Semestre
                ("25111", "Proyecto de Título I", 11, 4, 4, 12, dept_ind.id, True),
                ("25112", "Electivo Especialidad I", 11, 4, 0, 6, dept_ind.id, False),
                ("25113", "Electivo Especialidad II", 11, 4, 0, 6, dept_ind.id, False),
                # 12 Semestre
                ("25121", "Proyecto de Título II", 12, 4, 4, 14, dept_ind.id, True),
                ("25122", "Electivo Especialidad III", 12, 4, 0, 6, dept_ind.id, False),
                ("25123", "Electivo Especialidad IV", 12, 4, 0, 6, dept_ind.id, False),
            ]

            for cod, nom, niv, ht, hl, cred, prest_id, oblig in asignaturas_data:
                db.add(AsignaturaPlan(
                    plan_id=plan_ici.id,
                    codigo=cod,
                    nombre=nom,
                    nivel=niv,
                    horas_teoria=ht,
                    horas_lab=hl,
                    creditos=cred,
                    obligatoria=oblig,
                    modalidad="Presencial",
                    unidad_prestadora_id=prest_id,
                    clase_dato="documental"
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

        # 10. Usuarios del Sistema
        if db.query(Usuario).count() == 0:
            usuarios = [
                Usuario(username="director_civil", password_hash=hash_password("civil2026"), rol="director_escuela", alias_ficticio="Director Escuela Ing. Civil (S1)", clase_dato="ficticio"),
                Usuario(username="prestador_ciencias", password_hash=hash_password("ciencias2026"), rol="unidad_prestadora", alias_ficticio="Jefe Depto. Ciencias Básicas", clase_dato="ficticio"),
                Usuario(username="prestador_industrial", password_hash=hash_password("ind2026"), rol="unidad_prestadora", alias_ficticio="Jefe Depto. Ing. Industrial", clase_dato="ficticio"),
                Usuario(username="coordinador_s2", password_hash=hash_password("coord2026"), rol="coordinador_s2", alias_ficticio="Coordinador Académico Transversal (S2)", clase_dato="ficticio"),
                Usuario(username="autoridad_s3", password_hash=hash_password("decanato2026"), rol="autoridad_s3", alias_ficticio="Autoridad Facultativa (S3)", clase_dato="ficticio"),
                Usuario(username="auditor_s3_star", password_hash=hash_password("auditor2026"), rol="auditor_s3_star", alias_ficticio="Auditor de Calidad Docente (S3*)", clase_dato="ficticio"),
                Usuario(username="estudiante_consulta", password_hash=hash_password("consulta2026"), rol="usuario_consulta", alias_ficticio="Estudiante ICI (Consulta)", clase_dato="ficticio"),
            ]
            db.add_all(usuarios)
            db.commit()

        # 11. Cargar Solicitudes y Secciones para Escenarios de Prueba y Demo Clave
        # Requerimiento 1: Cálculo Diferencial (Semestre 1)
        asig_calc = db.query(AsignaturaPlan).filter_by(codigo="23011").first()
        asig_alg = db.query(AsignaturaPlan).filter_by(codigo="23012").first()
        asig_quim = db.query(AsignaturaPlan).filter_by(codigo="24013").first()
        asig_lider = db.query(AsignaturaPlan).filter_by(codigo="5102").first()  # Taller Liderazgo (10 nivel)
        asig_estrat = db.query(AsignaturaPlan).filter_by(codigo="25105").first() # Dirección Estratégica (10 nivel)
        doc1 = db.query(Docente).filter_by(alias="Docente 01 (Matemáticas)").first()
        doc2 = db.query(Docente).filter_by(alias="Docente 02 (Álgebra)").first()
        doc7 = db.query(Docente).filter_by(alias="Docente 07 (Gestión)").first()
        sala_cetec101 = db.query(Sala).filter_by(codigo="CETEC-101").first()
        sala_cetec201 = db.query(Sala).filter_by(codigo="CETEC-201").first() # cap 30

        if db.query(RequerimientoDocente).count() == 0:
            # Requerimiento Cálculo
            req_calc = RequerimientoDocente(
                escuela_id=escuela_civil.id,
                prestador_id=dept_cb.id,
                asignatura_plan_id=asig_calc.id,
                periodo_id=periodo_actual.id,
                modalidad="Presencial",
                horas_teoria=6,
                horas_lab=0,
                secciones_estimadas=1,
                cupo_estimado=40,
                fecha_limite="2026-01-15",
                estado="respondido",
                clase_dato="ficticio"
            )
            db.add(req_calc)
            db.commit()

            resp_calc = RespuestaDocente(
                requerimiento_id=req_calc.id,
                revision=1,
                factibilidad="confirmado",
                docente_sugerido_id=doc1.id,
                recursos_ofrecidos="Docente disponible lunes y martes en la mañana",
                responsable="Jefe Depto. Ciencias Básicas",
                clase_dato="ficticio"
            )
            db.add(resp_calc)

            # Requerimiento Álgebra
            req_alg = RequerimientoDocente(
                escuela_id=escuela_civil.id,
                prestador_id=dept_cb.id,
                asignatura_plan_id=asig_alg.id,
                periodo_id=periodo_actual.id,
                modalidad="Presencial",
                horas_teoria=6,
                horas_lab=0,
                secciones_estimadas=1,
                cupo_estimado=40,
                fecha_limite="2026-01-15",
                estado="respondido",
                clase_dato="ficticio"
            )
            db.add(req_alg)
            db.commit()

            resp_alg = RespuestaDocente(
                requerimiento_id=req_alg.id,
                revision=1,
                factibilidad="confirmado",
                docente_sugerido_id=doc2.id,
                recursos_ofrecidos="Docente disponible lunes a jueves",
                responsable="Jefe Depto. Ciencias Básicas",
                clase_dato="ficticio"
            )
            db.add(resp_alg)

            # Requerimiento Taller de Liderazgo (10 nivel)
            req_lid = RequerimientoDocente(
                escuela_id=escuela_civil.id,
                prestador_id=dept_ind.id,
                asignatura_plan_id=asig_lider.id,
                periodo_id=periodo_actual.id,
                modalidad="Presencial",
                horas_teoria=2,
                horas_lab=2,
                secciones_estimadas=1,
                cupo_estimado=35,
                fecha_limite="2026-01-15",
                estado="respondido",
                clase_dato="ficticio"
            )
            db.add(req_lid)

            # Requerimiento Química (Pendiente de respuesta para probar K4)
            req_quim = RequerimientoDocente(
                escuela_id=escuela_civil.id,
                prestador_id=dept_cb.id,
                asignatura_plan_id=asig_quim.id,
                periodo_id=periodo_actual.id,
                modalidad="Presencial",
                horas_teoria=6,
                horas_lab=0,
                secciones_estimadas=1,
                cupo_estimado=40,
                fecha_limite="2026-01-10", # Vencida para activar alerta y K4
                estado="enviado",
                clase_dato="ficticio"
            )
            db.add(req_quim)
            db.commit()

            # Crear secciones y propuestas iniciales para el Escenario Demostrativo (Colisión H02)
            sec_calc = Seccion(asignatura_plan_id=asig_calc.id, periodo_id=periodo_actual.id, requerimiento_id=req_calc.id, numero=1, cupo=35, clase_dato="ficticio")
            sec_alg = Seccion(asignatura_plan_id=asig_alg.id, periodo_id=periodo_actual.id, requerimiento_id=req_alg.id, numero=1, cupo=35, clase_dato="ficticio")
            sec_lid = Seccion(asignatura_plan_id=asig_lider.id, periodo_id=periodo_actual.id, requerimiento_id=req_lid.id, numero=1, cupo=35, clase_dato="ficticio")
            db.add_all([sec_calc, sec_alg, sec_lid])
            db.commit()

            prop_calc = PropuestaHorario(seccion_id=sec_calc.id, numero_version=1, estado="borrador", clase_dato="ficticio")
            prop_alg = PropuestaHorario(seccion_id=sec_alg.id, numero_version=1, estado="borrador", clase_dato="ficticio")
            prop_lid = PropuestaHorario(seccion_id=sec_lid.id, numero_version=1, estado="borrador", clase_dato="ficticio")
            db.add_all([prop_calc, prop_alg, prop_lid])
            db.commit()

            # Caso Demostrativo Inicial: Ambas secciones en CETEC-101 el LUNES 08:00 - 09:30 (Colisión H02)
            ses_calc = Sesion(
                propuesta_id=prop_calc.id, tipo="Teoría", dia="LUNES",
                bloque_inicio=1, bloque_fin=2, hora_inicio="08:00", hora_fin="09:30",
                docente_id=doc1.id, sala_id=sala_cetec101.id, clase_dato="ficticio"
            )
            ses_alg = Sesion(
                propuesta_id=prop_alg.id, tipo="Teoría", dia="LUNES",
                bloque_inicio=1, bloque_fin=2, hora_inicio="08:00", hora_fin="09:30",
                docente_id=doc2.id, sala_id=sala_cetec101.id, clase_dato="ficticio" # MISMA SALA H02!
            )
            # Sesión con H05: Taller de Liderazgo en CETEC-201 (Cupo 35 > Capacidad 30)
            ses_lid = Sesion(
                propuesta_id=prop_lid.id, tipo="Teoría", dia="MARTES",
                bloque_inicio=3, bloque_fin=4, hora_inicio="09:45", hora_fin="11:15",
                docente_id=doc7.id, sala_id=sala_cetec201.id, clase_dato="ficticio" # H05!
            )
            db.add_all([ses_calc, ses_alg, ses_lid])
            db.commit()

            # Alerta algedónica simulada inicial (por requerimiento de química vencido sin resolución)
            alerta = AlertaAlgedonica(
                asignatura_plan_id=asig_quim.id,
                periodo_id=periodo_actual.id,
                hito_id=hitos[0].id,
                motivo="Asignatura obligatoria de 1º semestre sin respuesta de docencia a 4 días del plazo límite.",
                estado="abierta",
                nivel_actual="S2",
                responsable_actual="Coordinador S2",
                alternativas_examinadas="Búsqueda de docentes alternativos en Depto. Ciencias Básicas.",
                clase_dato="ficticio"
            )
            db.add(alerta)
            db.commit()

        print("Seed completado exitosamente.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
