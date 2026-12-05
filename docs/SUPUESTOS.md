# SIGHA — SUPUESTOS.md

Documento de registro de supuestos conforme al principio obligatorio de no inventar información institucional y transparentar el origen de cada dato.

---

## (a) Consta en el informe, documentos normativos y fuentes entregadas

1. **Unidad Académica Focal**: La Escuela de Ingeniería Civil de la Facultad de Ingeniería de la Universidad de La Serena (FIULS), con foco curricular en la carrera de Ingeniería Civil Industrial (ICI, código de carrera 2501/0281).
2. **Currículo Antiguo ICI**: Plan de 12 semestres con 59 asignaturas documentadas en la malla oficial:
   - *1º Semestre*: Cálculo Diferencial, Álgebra, Química General, Introducción a la Ingeniería Civil Industrial, Taller de Estrategias de Aprendizaje para Ingenieros.
   - *2º Semestre*: Cálculo Integral, Álgebra Lineal, Física Newtoniana para Ingenieros, Filosofía de las Ciencias de la Ingeniería.
   - *3º Semestre*: Cálculo Vectorial, Ecuaciones Diferenciales, Dibujo de Ingeniería, Fundamentos de Programación y Computación, Taller de Habilidades Comunicativas para Ingenieros.
   - *4º Semestre*: Termodinámica, Estadística Aplicada, Electromagnetismo, Mecánica Estática, Taller de Creatividad.
   - *5º Semestre*: Métodos Numéricos, Ingeniería de Materiales, Óptica y Ondas, Mecánica de Sólidos, Inglés para Ingenieros I.
   - *6º Semestre*: Mecánica de Fluidos, Fundamentos de la Economía, Análisis Multivariante y Econometría, Investigación de Operaciones, Inglés para Ingenieros II.
   - *7º Semestre*: Tecnologías de la Información, Administración de Empresas, Contabilidad General y de Costos, Modelos Estocásticos y Simulación, Marketing, Inglés para Ingenieros III.
   - *8º Semestre*: Ingeniería de Software, Taller de Trabajo en Equipo, Preparación y Evaluación de Proyectos, Producción, Gestión del Capital Humano, Inglés para Ingenieros IV.
   - *9º Semestre*: Teoría de Sistemas, Taller de Innovación y Emprendimiento, Evaluación Social de Proyectos, Procesos Industriales, Gestión Financiera, Derecho Empresarial.
   - *10º Semestre*: Sistemas de Información para la Gestión, Taller de Liderazgo, Gestión de Proyectos, Gestión de la Producción, Dirección Estratégica, Prevención de Riesgos y Medio Ambiente.
   - *11º Semestre*: Proyecto de Título I, Electivo Especialidad I, Electivo Especialidad II.
   - *12º Semestre*: Proyecto de Título II, Electivo Especialidad III, Electivo Especialidad IV.
3. **Estructura Oficial de Bloques Horarios ULS**: Malla semanal (Lunes a Sábado) compuesta por 14 bloques pedagógicos de 45 minutos en intervalos semiabiertos `[inicio, fin)`:
   - `[01]` 08:00 – 08:45
   - `[02]` 08:45 – 09:30
   - `[03]` 09:45 – 10:30
   - `[04]` 10:30 – 11:15
   - `[05]` 11:30 – 12:15
   - `[06]` 12:15 – 13:00
   - *Pausa de Almuerzo Institucional*: 13:00 – 14:30
   - `[07]` 14:30 – 15:15
   - `[08]` 15:15 – 16:00
   - `[09]` 16:15 – 17:00
   - `[10]` 17:00 – 17:45
   - `[11]` 18:00 – 18:45
   - `[12]` 18:45 – 19:30
   - `[13]` 19:30 – 20:15
   - `[14]` 20:15 – 21:00
4. **Métricas de Diagnóstico Estudiantil (Encuesta n=29)**:
   - **K1 (Choques percibidos)**: 62.1% (18 de 29). Muestra voluntaria exploratoria, no probabilística.
   - **K2 (Cambios percibidos)**: 55.2% (16 de 29). Experiencia subjetiva de cambios sobre horarios comunicados.
   - Ambas métricas se presentan de forma estática en la tarjeta «Antecedentes del diagnóstico» y no se fusionan con KPI operativos.
5. **Alineación MSV (Stafford Beer)**:
   - **S1 (Operación)**: Las 5 Escuelas de la Facultad, S1a–S1e: Ingeniería Civil (focal), Minas y Mecánica, Alimentos, Construcción y Arquitectura (Informe 3).
   - **Unidades Prestadoras**: Departamentos académicos proveedores de recursos y docencia (no son S1 en este foco).
   - **S2 (Coordinación)**: Amortiguación de oscilaciones entre niveles, detección y conciliación de choques horarios y salas.
   - **S3 (Control Interno)**: Asignación de recursos no conciliados, gestión de excepciones formalizadas.
   - **S3* (Auditoría Esporádica)**: Monitoreo muestral (criterio piloto 10%, mín. 5) sobre cambios posteriores a publicación.
   - **S4 (Inteligencia / Entorno)**: Análisis prospectivo, estacionalidad y escenarios sintéticos de carga.
   - **S5 (Política e Identidad)**: Definición de directrices de Facultad y clausura decisional.
   - **Canal Algedónico**: Escalamiento de dolor organizacional por vía rápida (S2 -> S3 -> S5).
6. **Estados Excluyentes de Versiones**: Cada sección: `Borrador` -> `En revisión` -> `Validado` -> `Aprobado`. La publicación es de la programación completa del período: existe una sola programación vigente por período (Informe 3).

---

## (b) Se asumió para el diseño

1. **Unidades Prestadoras Sintéticas**:
   - Dpto. de Ciencias Básicas (presta docencia en Matemáticas, Física y Química).
   - Dpto. de Ingeniería Industrial (presta docencia en Gestión, Operaciones y Economía).
   - Dpto. de Computación (presta docencia en Programación y Software).
   - Dpto. de Mecánica y Materiales (presta docencia en Estática, Fluidos y Materiales).
2. **Cuerpo Docente y Espacios Ficticios**:
   - Docentes modelados con alias sintéticos (`Docente 01` a `Docente 12`) y jornadas laborales estándar (40h completa, 20h parcial, 12h adjunto).
   - Aulas y laboratorios modelados con capacidades reales de prueba (Aula Magna 90, Salas CETEC-101/201/202 de 30 a 45 puestos, Laboratorios de Computación 1 y 2, Laboratorio de Métodos, Taller de Dibujo).
3. **Severidad y Comportamiento de H06**:
   - Choque entre dos asignaturas obligatorias del mismo nivel catalogado por defecto como **Condicionada** (alerta que permite conciliación justificada o escalamiento).
4. **Roles y Autenticación**:
   - Autenticación rápida por sesión para la demo con cambio dinámico de rol (Director de Escuela, Prestador, Coordinador S2, Autoridad S3, Auditor S3*, Consulta) respetando matriz de permisos RBAC.

---

## (c) Debe confirmarse con la ULS o contraparte institucional

1. **Instancia Resolutiva Final**: Determinación reglamentaria exacta sobre si la aprobación formal de la versión final recae en el Consejo de Escuela, el Director de Departamento, el Decano o la Dirección de Docencia.
2. **Reglamento de Préstamo Inter-Facultad / Inter-Departamento**: Criterios formales de prioridad para la reserva de aulas entre diferentes escuelas de la Facultad de Ingeniería.
3. **Plazo Institucional de Publicación**: Número exacto de semanas antes del inicio de semestre fijado en el calendario académico institucional para activar el umbral del canal algedónico.
