"""Catálogo curricular maestro (RF01).

Fuente única: planilla "Asignaturas Ingeniería Civil Industrial ULS.xlsx" (plan antiguo, 12 niveles,
59 asignaturas), transcrita sin cambios en app/data/catalogo_ici_plan_antiguo.csv según las tablas
de la especificación técnica de correcciones (pp. 3–5).

- Códigos, nombre, nivel, T/L/CT y periodicidad se copian exactamente de la fuente.
- El requisito se conserva literal (requisito_original) y además se normaliza:
  * por código -> tabla asignatura_prerrequisito (FK);
  * por nivel ("7º Nivel") -> requisito_nivel.
- Referencias con ceros iniciales (03041, 07034, 05062...) se conservan literales y se resuelven
  por coincidencia numérica ÚNICA dentro del mismo plan; la transformación queda en el reporte.
- Obligatoriedad y unidad prestadora NO vienen en la planilla: se marcan como simuladas.
"""
import csv
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

RUTA_CSV = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "catalogo_ici_plan_antiguo.csv")
FUENTE = "Asignaturas Ingeniería Civil Industrial ULS.xlsx (plan antiguo), transcrita en catalogo_ici_plan_antiguo.csv"
PERIODICIDAD = {"A": "Anual", "S": "Semestral"}
RE_NIVEL = re.compile(r"^\s*(\d{1,2})\s*º\s*Nivel\s*$", re.IGNORECASE)


@dataclass
class FilaCatalogo:
    fila: int
    codigo: str
    nombre: str
    nivel: int
    horas_teoria: int
    horas_lab: int
    creditos: int
    requisito_original: str
    periodicidad: str
    requisitos_codigo: List[str] = field(default_factory=list)  # literales de la fuente
    requisito_nivel: Optional[int] = None


def leer_catalogo(ruta: str = RUTA_CSV) -> List[FilaCatalogo]:
    filas: List[FilaCatalogo] = []
    with open(ruta, encoding="utf-8", newline="") as f:
        for i, r in enumerate(csv.DictReader(f, delimiter=";"), start=2):
            req = (r["requisitos"] or "").strip()
            fc = FilaCatalogo(
                fila=i,
                codigo=r["codigo"].strip(),
                nombre=r["nombre"].strip(),
                nivel=int(r["nivel"]),
                horas_teoria=int(r["horas_teoria"]),
                horas_lab=int(r["horas_lab"]),
                creditos=int(r["creditos"]),
                requisito_original=req,
                periodicidad=PERIODICIDAD[r["periodicidad"].strip()],
            )
            m = RE_NIVEL.match(req)
            if m:
                fc.requisito_nivel = int(m.group(1))
            elif req:
                fc.requisitos_codigo = [c.strip() for c in req.split(",") if c.strip()]
            filas.append(fc)
    return filas


def resolver_codigo(literal: str, codigos: List[str]) -> Tuple[Optional[str], str]:
    """Resuelve un código de requisito contra los códigos del plan.
    Devuelve (codigo_resuelto | None, nota). Exacto primero; si no, coincidencia numérica única."""
    if literal in codigos:
        return literal, "exacto"
    candidatos = [c for c in codigos if c.isdigit() and literal.isdigit() and int(c) == int(literal)]
    if len(candidatos) == 1:
        return candidatos[0], f"'{literal}' resuelto como '{candidatos[0]}' por coincidencia numérica única"
    if not candidatos:
        return None, f"'{literal}' no existe en el plan"
    return None, f"'{literal}' es ambiguo: {candidatos}"


def conciliar(filas: List[FilaCatalogo]) -> Dict:
    """Valida el lote antes de cargarlo: duplicados, dominios y referencias. No escribe nada."""
    codigos = [f.codigo for f in filas]
    errores, transformaciones = [], []
    duplicados = sorted({c for c in codigos if codigos.count(c) > 1})
    for d in duplicados:
        errores.append(f"Código duplicado: {d}")
    for f in filas:
        if not 1 <= f.nivel <= 12:
            errores.append(f"Fila {f.fila} ({f.codigo}): nivel fuera de rango {f.nivel}")
        if min(f.horas_teoria, f.horas_lab, f.creditos) < 0:
            errores.append(f"Fila {f.fila} ({f.codigo}): horas o créditos negativos")
        for lit in f.requisitos_codigo:
            res, nota = resolver_codigo(lit, codigos)
            if res is None:
                errores.append(f"Fila {f.fila} ({f.codigo}): requisito {nota}")
            elif res == f.codigo:
                errores.append(f"Fila {f.fila} ({f.codigo}): requisito propio")
            elif nota != "exacto":
                transformaciones.append(f"Fila {f.fila} ({f.codigo}): {nota}")
    return {
        "filas": len(filas),
        "anuales": sum(1 for f in filas if f.periodicidad == "Anual"),
        "con_laboratorio": sum(1 for f in filas if f.horas_lab > 0),
        "con_requisito": sum(1 for f in filas if f.requisito_original),
        "requisitos_por_codigo": sum(len(f.requisitos_codigo) for f in filas),
        "requisitos_por_nivel": sum(1 for f in filas if f.requisito_nivel),
        "duplicados": duplicados,
        "errores": errores,
        "transformaciones": transformaciones,
        "valido": not errores,
    }


def detectar_ciclos(aristas: Dict[str, List[str]]) -> List[str]:
    """Devuelve los códigos que participan en un ciclo de prerrequisitos (debe ser vacío)."""
    visitado, en_pila, en_ciclo = set(), set(), set()

    def dfs(n):
        visitado.add(n)
        en_pila.add(n)
        for m in aristas.get(n, []):
            if m in en_pila:
                en_ciclo.update({n, m})
            elif m not in visitado:
                dfs(m)
        en_pila.discard(n)

    for n in list(aristas):
        if n not in visitado:
            dfs(n)
    return sorted(en_ciclo)
