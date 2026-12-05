# SIGHA — Diagramas de Arquitectura y Ciclo de Vida

Diagramas conceptuales y operativos conforme a los requisitos de la entrega.

---

## 1. Diagrama de Estados: Ciclo de Vida de Versiones de Horario

```mermaid
stateDiagram-v2
    [*] --> Borrador: Creación inicial de propuesta (S2)
    Borrador --> EnRevision: Enviar a revisión (permite conflictos visibles)
    EnRevision --> Borrador: Rechazo con observaciones
    EnRevision --> Validado: Validación superada (0 bloqueantes abiertos, horas cubiertas)
    Validado --> Borrador: Solicitud de ajuste de recursos
    Validado --> Aprobado: Aprobación formal por Autoridad S3
    Aprobado --> Publicado: Publicación oficial y fecha de corte
    Publicado --> [*]: Incluida en la única programación vigente del período
    
    note right of Validado
        Para pasar a Validado o Publicado
        se exige cero conflictos bloqueantes (H01/H02/H03/H05)
        y disponibilidad confirmada por prestador.
    end note
```

---

## 2. Diagrama de Estados: Circuito de Solicitudes Docentes

```mermaid
stateDiagram-v2
    [*] --> Pendiente: Escuela S1 define necesidad curricular
    Pendiente --> Enviado: Emisión formal a Departamento Prestador
    Enviado --> Respondido: Prestador emite respuesta
    
    state Respondido {
        [*] --> Confirmado: Docente y franja confirmados
        [*] --> Condicionado: Restricciones de horario o capacidad
        [*] --> NoFactible: Sin cobertura disponible
    }
    
    Respondido --> Cerrado: Secciones ofertadas e integradas a grilla
```

---

## 3. Diagrama Entidad-Relación (DER) Simplificado

```mermaid
erDiagram
    ESCUELA ||--o{ PROGRAMA : administra
    ESCUELA ||--o{ REQUERIMIENTO_DOCENTE : emite
    PROGRAMA ||--o{ PLAN_CURRICULAR : contiene
    PLAN_CURRICULAR ||--o{ ASIGNATURA_PLAN : compone
    UNIDAD_PRESTADORA ||--o{ DOCENTE : vincula
    UNIDAD_PRESTADORA ||--o{ REQUERIMIENTO_DOCENTE : recibe
    REQUERIMIENTO_DOCENTE ||--o{ RESPUESTA_DOCENTE : registra
    REQUERIMIENTO_DOCENTE ||--o{ SECCION : origina
    SECCION ||--o{ PROPUESTA_HORARIO : versiona
    PROPUESTA_HORARIO ||--o{ SESION : programa
    PROPUESTA_HORARIO ||--o{ VALIDACION_CONFLICTO : evalua
    PROPUESTA_HORARIO ||--o{ PUBLICACION_VERSION : oficializa
    SALA ||--o{ SESION : asignada
    DOCENTE ||--o{ SESION : dicta
    VALIDACION_CONFLICTO ||--o{ ALTERNATIVA_CONFLICTO : sugiere
```
