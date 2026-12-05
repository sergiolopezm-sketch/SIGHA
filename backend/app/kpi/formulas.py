"""Fórmulas de los indicadores K3–K7 (versión de fórmula 2, especificación técnica pp. 6–7).

Funciones puras: reciben los registros ya filtrados por escuela (S1), período y corte, y devuelven
numerador, denominador y valor. Si el denominador es 0 el resultado es N/C con motivo, nunca 0 %.
"""
from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import Dict, Iterable, List, Optional, Set, Tuple, Union

VERSION_FORMULA = "2"


@dataclass
class ResultadoKpi:
    id: str
    nombre: str
    formula: str
    numerador: Optional[int]
    denominador: Optional[int]
    valor: Optional[float]
    meta: Optional[float]
    sentido: str  # "max" (mayor es mejor), "min" (menor es mejor) o "revisar"
    motivo_nc: Optional[str] = None
    detalle: List[str] = field(default_factory=list)

    @property
    def estado(self) -> str:
        if self.valor is None:
            return "nc"
        if self.meta is None:
            return "revisar"
        if self.sentido == "min":
            return "cumple" if self.valor <= self.meta else "incumple"
        if self.sentido == "revisar":
            return "cumple" if self.valor >= self.meta else "revisar"
        return "cumple" if self.valor >= self.meta else "incumple"


def porcentaje(num: int, den: int) -> Optional[float]:
    if den <= 0:
        return None
    return round(100.0 * num / den, 2)


def fin_del_dia(d: Union[str, date, datetime]) -> datetime:
    """Un hito expresado solo como fecha vence al final de ese día."""
    if isinstance(d, datetime):
        return d
    if isinstance(d, str):
        d = date.fromisoformat(d[:10])
    return datetime.combine(d, time(23, 59, 59))


def k3(evaluadas: Set[int], secciones_bloqueadas: Iterable[Iterable[int]]) -> Tuple[int, int, Optional[float]]:
    """K3 = 100 × secciones distintas afectadas por ≥1 bloqueo abierto / secciones distintas evaluadas.
    `secciones_bloqueadas` es una colección de grupos de secciones (participantes de cada conflicto)."""
    afectadas = set()
    for grupo in secciones_bloqueadas:
        afectadas |= set(grupo)
    afectadas &= set(evaluadas)
    return len(afectadas), len(evaluadas), porcentaje(len(afectadas), len(evaluadas))


def k4(requerimientos: Iterable[Tuple[Union[str, date], Optional[datetime]]],
       corte: datetime) -> Tuple[int, int, Optional[float]]:
    """K4 = 100 × requerimientos vencidos con primera respuesta válida a tiempo / requerimientos vencidos al corte.
    Cada elemento: (fecha_limite, fecha_primera_respuesta_valida | None)."""
    universo = [(fin_del_dia(pl), r) for pl, r in requerimientos if fin_del_dia(pl) <= corte]
    oportunos = [1 for pl, r in universo if r is not None and r <= pl]
    return len(oportunos), len(universo), porcentaje(len(oportunos), len(universo))


def k5(conflictos: Iterable[Tuple[datetime, Optional[datetime]]],
       corte: datetime) -> Tuple[int, int, Optional[float]]:
    """K5 = 100 × conflictos distintos vencidos cerrados a plazo / conflictos distintos vencidos al corte.
    Cada elemento: (fecha_limite_resolucion, fecha_cierre | None). Un cierre posterior al corte no cuenta."""
    universo = [(pl, c) for pl, c in conflictos if pl <= corte]
    oportunos = [1 for pl, c in universo if c is not None and c <= pl and c <= corte]
    return len(oportunos), len(universo), porcentaje(len(oportunos), len(universo))


def k6(secciones_requeridas: Iterable[Tuple[Union[str, date], Optional[datetime]]],
       corte: datetime) -> Tuple[int, int, Optional[float]]:
    """K6 = 100 × secciones requeridas con primera publicación válida dentro del hito / secciones requeridas al hito.
    Cada elemento: (fecha_hito_publicacion, fecha_primera_publicacion | None). Incluye secciones sin propuesta."""
    universo = [(fin_del_dia(h), p) for h, p in secciones_requeridas if fin_del_dia(h) <= corte]
    oportunas = [1 for h, p in universo if p is not None and p <= h]
    return len(oportunas), len(universo), porcentaje(len(oportunas), len(universo))


def k7(publicadas: Set[int], cambios_bloque: Iterable[int]) -> Tuple[int, int, Optional[float]]:
    """K7 = 100 × (SP − SM) / SP. SP = secciones distintas publicadas; SM = secciones de SP con ≥1 cambio de
    bloque posterior a su primera publicación (una sección modificada varias veces cuenta una vez)."""
    sp = set(publicadas)
    sm = set(cambios_bloque) & sp
    return len(sp) - len(sm), len(sp), porcentaje(len(sp) - len(sm), len(sp))
