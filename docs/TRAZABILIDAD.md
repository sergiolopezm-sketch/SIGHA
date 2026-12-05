# SIGHA — TRAZABILIDAD.md

Matriz de Trazabilidad entre Requerimientos Funcionales (RF), Subsistemas del Modelo de Sistema Viable (MSV), Objetivos Específicos del Informe, Pantallas/Módulos de la UI y Pruebas Automatizadas asociadas.

| Requerimiento Funcional (RF) | Subsistema MSV | Objetivo Específico | Pantalla / Módulo UI | Pruebas Automatizadas | Estado de Ejecución |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **RF01**: Catálogo de Asignaturas y Plan Curricular | S1 (Operación) | OE1: Modelar la oferta y necesidades curriculares | Planificación Curricular (`/catalogo`) | Test 15: Integridad curricular por plan | Planificado |
| **RF02**: Emisión de Solicitudes Docentes | S1 (Operación) | OE1: Formalizar la demanda de servicios académicos | Solicitudes Docentes (`/solicitudes`) | Test 13: Imposibilidad de auto-confirmar sin prestador | Planificado |
| **RF03**: Respuesta y Disponibilidad de Unidades Prestadoras | S1 / S2 | OE2: Gestionar compromisos y capacidades docentes | Bandeja Prestador y Disponibilidad (`/disponibilidad`) | Test 06: Docente no confirmado bloquea publicación | Planificado |
| **RF04**: Programación de Secciones y Sesiones | S2 (Coordinación) | OE2: Coordinar franjas y asignación de recursos | Grilla Semanal (`/grilla`) | Test 03: Intervalos contiguos sin solapamiento | Planificado |
| **RF05**: Detección de Conflictos Horarios y Recursos | S2 (Coordinación) | OE2: Prevenir colisiones duras y blandas | Panel de Conflictos (`/grilla`) | Tests 01, 02, 04, 05, 07 (H01 a H06) | Planificado |
| **RF06**: Conciliación y Asignación de Alternativas | S2 (Coordinación) | OE2: Amortiguar oscilaciones y resolver choques | Buscador de Alternativas (`/grilla`) | Caso Demostrativo (Colisión H02 y solución) | Planificado |
| **RF07**: Escalamiento de Conflictos No Conciliados | S2 -> S3 | OE3: Asegurar gobernanza en decisiones residuales | Escalamiento S3 (`/control`) | Test 18: Escalamiento secuencial a S3 | Planificado |
| **RF08**: Validación y Aprobación de Versiones | S3 (Control) | OE3: Controlar la calidad previa a la oficialización | Control de Versiones (`/versiones`) | Tests 08, 12: Estados excluyentes y validación dura | Planificado |
| **RF09**: Publicación Oficial de Horarios | S3 / S5 | OE3: Publicar única versión vigente oficial | Publicación Vigente (`/versiones`) | test_una_sola_programacion_vigente_por_periodo | Implementado |
| **RF10**: Gestión Trazable de Cambios Posteriores | S3* (Auditoría) | OE3: Preservar estabilidad y registrar modificaciones | Comparador Diff (`/versiones`) | Test 09: Bitácora inmutable de cambio | Planificado |
| **RF11**: Analítica de Horarios y Reportes | S4 (Inteligencia) | OE4: Evaluar estabilidad y escenarios prospectivos | Indicadores y Analítica (`/kpi`) | Tests 10, 16: KPI K1 a K7 y "No calculable" | Planificado |
| **RF12**: Simulación Estudiantil de Topes | S1 (Consulta) | OE1: Apoyar la toma informada sin inscripción | Simulación Estudiantil (`/simulacion`) | Simulación de choques entre asignaturas | Planificado |
| **RF13**: Canal Algedónico de Alerta Crítica | Algedónico (S2->S3->S5) | OE3: Prevenir crisis de asignaturas sin cobertura | Expediente Algedónico (`/algedonico`) | Test 18: Escalamiento S2 -> S3 -> S5 | Planificado |
