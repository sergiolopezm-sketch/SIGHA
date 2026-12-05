# SIGHA — DECISIONES.md

Registro de decisiones de diseño y arquitectura (Architecture Decision Records - ADR) para SIGHA.

---

## ADR 01: Enfoque de Proceso Centrado en Solicitudes Docentes

- **Contexto**: El prototipo anterior iniciaba directamente en la creación de secciones y horarios en la grilla, omitiendo el origen administrativo del proceso universitario.
- **Decisión**: Se implementa como núcleo el flujo de requerimientos de docencia desde la Escuela de Ingeniería Civil (S1) hacia los Departamentos prestadores, seguido de la respuesta formal de estos con su disponibilidad de recursos, antes de permitir la generación de propuestas horarias.
- **Alternativa descartada**: Comenzar con la oferta libre de secciones en la grilla. Se descartó porque no refleja la gobernanza universitaria investigada en el informe.

---

## ADR 02: Separación Estricta entre Reglas de Negocio Puras y Persistencia

- **Contexto**: Las reglas de validación de conflictos (H01–H08) deben ser verificables en milisegundos y evaluables tanto en pruebas unitarias como en simulaciones y motores de alternativas.
- **Decisión**: El paquete `rules` opera con funciones puras sobre estructuras de datos en memoria (sesiones, recursos, intervalos semiabiertos `[inicio, fin)`), sin acoplamiento a base de datos ni I/O.
- **Alternativa descartada**: Validadores mediante consultas SQL directas en base de datos. Se descartó por lentitud y dificultad de testeo unitario aislado.

---

## ADR 03: Estructura de Bloques Horarios de 45 Minutos ULS

- **Contexto**: La ULS utiliza un sistema modular de 14 bloques pedagógicos de 45 minutos (08:00 a 21:00) con pausas de 15 minutos y un intervalo de almuerzo de 13:00 a 14:30.
- **Decisión**: Se adopta la tabla canónica de 14 bloques de 45 minutos. Los cálculos de colisión operan sobre intervalos semiabiertos `[inicio, fin)`, garantizando que una sesión que finaliza a las 09:30 no colisione con otra que inicia a las 09:30.
- **Alternativa descartada**: Bloques continuos genéricos de 60 o 90 minutos.

---

## ADR 04: Control de Concurrencia Optimista y Máquina de Estados Excluyente

- **Contexto**: Múltiples coordinadores o la autoridad pueden revisar y editar propuestas simultáneamente.
- **Decisión**: Se incluye un campo `version` numérico en todas las entidades editables (`PropuestaHorario`, `RequerimientoDocente`, etc.). Las transiciones de estado de versiones son estrictamente secuenciales: `Borrador` -> `En revisión` -> `Validado` -> `Aprobado` -> `Publicado`. Ninguna entidad puede ostentar simultáneamente la condición de Borrador y Oficial Vigente.
- **Alternativa descartada**: Bloqueo pesimista de filas en base de datos. Se descartó por riesgo de bloqueos huérfanos en sesiones web.

---

## ADR 05: Segregación Analítica de Métricas de Diagnóstico (K1-K2) y Operativas (K3-K7)

- **Contexto**: La encuesta exploratoria estudiantil ($n=29$) mide percepción de choques y cambios, no tasas institucionales auditadas.
- **Decisión**: K1 y K2 se confinan en una tarjeta fija titulada «Antecedentes del diagnóstico». Los KPI operativos (K3 a K7) se calculan en tiempo real sobre las versiones y bitácoras del sistema. Si faltan datos en una métrica, el sistema muestra «No calculable», nunca cero.
- **Alternativa descartada**: Integrar K1 y K2 como una serie de tiempo continua junto a las métricas de operación.
