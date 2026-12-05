# SIGHA — Sistema de Información para la Gestión de Horarios Académicos

> **Prototipo académico no oficial** desarrollado para la Escuela de Ingeniería Civil de la Universidad de La Serena (ULS), con foco curricular en **Ingeniería Civil Industrial (ICI)**.  
> Los datos de docentes, salas y autoridades son 100% ficticios. El catálogo de 59 asignaturas proviene de la planilla documental del plan antiguo de 12 semestres.

---

## 1. Arquitectura del Proyecto

```
/sigha
  /backend
    /app
      /domain        # Modelos puros y estructuras de tiempo [inicio, fin)
      /rules         # Motor de validación pura H01–H08 (sin I/O ni dependencias de BD)
      /services      # Lógica de conciliación y servicios de dominio
      /api           # Rutas FastAPI y esquemas Pydantic
      /db            # Modelos SQLAlchemy 2, SQLite con foreign keys y semilla
    /tests           # Suite unitaria y de integración (pytest)
  /frontend
    /src             # Aplicación React + TypeScript + Vite + Tailwind CSS
  /docs              # SUPUESTOS.md, DECISIONES.md, TRAZABILIDAD.md, DIAGRAMAS.md
```

---

## 2. Ejecución Rápida (1 Solo Clic)

Para que el sistema quede disponible de inmediato sin tener que abrir consolas manualmente, se incluye el ejecutor automático:

👉 **Haga doble clic en [`iniciar_SIGHA.bat`](file:///c:/Users/lopez/Downloads/antitest/iniciar_SIGHA.bat)**

Este archivo realiza automáticamente:
1. Comprueba si el backend FastAPI está activo; si no, lo inicia en segundo plano en el puerto `8000`.
2. Comprueba si el frontend Vite está activo; si no, lo inicia en segundo plano en el puerto `5173`.
3. Abre automáticamente tu navegador predeterminado en **`http://localhost:5173/`**.

---

### Ejecución Manual por Consola (Opcional)

```powershell
cd backend
$env:PYTHONPATH = "."
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
- API REST disponible en: `http://localhost:8000`
- Documentación interactiva Swagger: `http://localhost:8000/docs`

### B. Iniciar el Frontend (React + Vite)

```powershell
cd frontend
npm run dev
```
- Aplicación Web disponible en: `http://localhost:5173`

---

## 3. Ejecución de Pruebas Automatizadas

La suite de pruebas incluye validaciones unitarias puras del motor de reglas (H01–H08) y pruebas de integración sobre los endpoints de la API:

```powershell
cd backend
$env:PYTHONPATH = "."
.\.venv\Scripts\python.exe -m pytest tests -v
```

**Resultado esperado:** 13 pruebas aprobadas (100% éxito):
- `test_h01_colision_docente` PASSED
- `test_h02_superposicion_sala` PASSED
- `test_intervalos_contiguos_sin_solapamiento` (09:30 fin / 09:30 inicio sin falso choque) PASSED
- `test_h05_capacidad_aula_insuficiente` (Cupos propuestos 35 · Capacidad de sala 30) PASSED
- `test_h03_incompatibilidad_tipo_sala` PASSED
- `test_docente_no_confirmado` PASSED
- `test_h06_cruce_obligatorias_mismo_nivel` PASSED
- `test_escuelas_incluye_6_con_civil_focal` PASSED
- `test_catalogo_59_asignaturas_plan_antiguo` PASSED
- `test_conflictos_detecta_h02_y_h05` PASSED
- `test_caso_demostrativo_resuelve_h02_y_publica_v2` PASSED
- `test_generar_nivel_automatico_10_nivel` PASSED
- `test_kpis_estructura_y_valores` (K1-K2 y K3-K7) PASSED

---

## 4. Demostración del Caso Clave

En la pantalla **Grilla Semanal y Conflictos (S2)** se incluyen dos botones de acción directa:

1. **Caso Demo Clave (H02)**:
   - Estado inicial: Cálculo Diferencial y Álgebra compiten por el aula `CETEC-101` el lunes a las 08:00 (colisión H02).
   - Acción: Al presionar el botón, el coordinador S2 concilia el choque trasladando Álgebra al martes a las 08:00, superando las validaciones y publicando la versión v2 validada.
2. **Generar 10º Nivel**:
   - Programa automáticamente las 6 asignaturas del 10º semestre en franjas limpias sin colisiones entre sí.

---

## 5. Usuarios y Roles de Demostración

| Perfil / Rol | Usuario | Rol Técnico | Permisos |
| :--- | :--- | :--- | :--- |
| **Director Escuela** | `director_civil` | `director_escuela` | Definir necesidades curriculares y emitir solicitudes S1 |
| **Prestador Ciencias** | `prestador_ciencias` | `unidad_prestadora` | Confirmar disponibilidad y asignar docentes |
| **Coordinador S2** | `coordinador_s2` | `coordinador_s2` | Grilla semanal, detección H01-H08 y conciliación |
| **Autoridad S3** | `autoridad_s3` | `autoridad_s3` | Resolver excepciones y autorizar publicación vigente |
| **Auditor S3\*** | `auditor_s3_star` | `auditor_s3_star` | Muestreo piloto del 10% de cambios posteriores |
| **Estudiante** | `estudiante_consulta` | `usuario_consulta` | Simulación de topes sin inscripción formal |
