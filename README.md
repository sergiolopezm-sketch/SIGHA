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

**Resultado esperado:** 66 pruebas aprobadas. Incluyen las pruebas de aceptación PT43–PT60 de la especificación técnica (`tests/test_especificacion.py`):
catálogo 59/59 contra la planilla, integridad de la base de datos, avance mixto 5081/5102 (H06), H05 bloqueante, fórmulas K3–K7 con los
casos numéricos de la especificación, filtros por escuela/período/corte, disparo automático y cierre de alertas, publicación con aviso de
cambios y autenticación de prueba. Las pruebas reinician `backend/sigha.db` con la semilla.

---

## 4. Demostración del Caso Clave

En la pantalla **Grilla Semanal y Conflictos (S2)** se incluyen dos botones de acción directa:

1. **Caso Demo Clave (H02)**:
   - Estado inicial: Cálculo Diferencial y Álgebra compiten por el aula `CETEC-101` el lunes a las 08:00 (colisión H02).
   - Acción: Al presionar el botón, el coordinador S2 concilia el choque trasladando Álgebra al martes a las 08:00, superando las validaciones y publicando la versión v2 validada.
2. **Generar 10º Nivel**:
   - Programa automáticamente las 6 asignaturas del 10º semestre en franjas limpias sin colisiones entre sí.

---

## 5. Acceso: demostración abierta y acceso autenticado de prueba

- **Demostración abierta (por defecto):** se entra sin contraseña y se elige el rol con el selector "Rol activo". Demuestra roles, no identidad.
- **Acceso autenticado de prueba:** botón **Ingresar** con una de las cuentas ficticias de abajo. Con la sesión iniciada, el servidor toma el
  rol del token firmado (8 horas de vigencia) e ignora el selector. Con `SIGHA_MODO_DEMO=0` el servidor exige iniciar sesión.
- En ambos modos el servidor verifica el permiso de cada operación de escritura (403 si el rol no corresponde).

| Perfil / Rol | Usuario | Contraseña de prueba | Rol técnico | Puede escribir |
| :--- | :--- | :--- | :--- | :--- |
| Director Escuela (S1) | `director_civil` | `civil2026` | `director_escuela` | Emitir solicitudes; alerta directa a S5 |
| Prestador Ciencias Básicas | `prestador_ciencias` | `ciencias2026` | `unidad_prestadora` | Responder solicitudes; alerta directa a S5 |
| Prestador Ing. Industrial | `prestador_industrial` | `ind2026` | `unidad_prestadora` | Responder solicitudes; alerta directa a S5 |
| Coordinador S2 | `coordinador_s2` | `coord2026` | `coordinador_s2` | Conciliar, generar grilla, enviar a revisión y validar, escalar alertas |
| Autoridad S3 | `autoridad_s3` | `decanato2026` | `autoridad_s3` | Aprobar (con fundamento), publicar la programación del período, escalar alertas |
| Consejo de Facultad (S5) | `politica_s5` | `consejo2026` | `politica_s5` | Recibir, decidir y cerrar alertas algedónicas |
| Auditor S3\* | `auditor_s3_star` | `auditor2026` | `auditor_s3_star` | Solo lectura (incluida la bitácora) |
| Estudiante | `estudiante_consulta` | `consulta2026` | `usuario_consulta` | Solo consulta |

Son cuentas ficticias de prueba: no contienen datos personales. La clave de firma de los tokens se configura con la variable de entorno
`SIGHA_JWT_SECRET` (no se guarda en el repositorio).

## 6. Catálogo curricular

El catálogo se carga desde `backend/app/data/catalogo_ici_plan_antiguo.csv`, transcripción de la planilla "Asignaturas Ingeniería Civil Industrial
ULS" (plan antiguo, 12 niveles, 59 asignaturas) según las tablas de la especificación técnica. Antes de cargar se concilia el lote
(`backend/app/db/catalogo.py`): duplicados, dominios, prerrequisitos por código (con resolución de ceros iniciales) y por nivel. La unidad
prestadora y la obligatoriedad no vienen en la planilla y se marcan como simuladas.
