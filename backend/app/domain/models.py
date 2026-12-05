"""Domain entities and value objects for SIGHA.
Pure business models without direct ORM or database coupling.
"""
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime, date, time
from typing import Optional, List, Dict, Any


class ClaseDato(str, Enum):
    FICTICIO = "ficticio"
    DOCUMENTAL = "documental"
    OPERATIVO_VALIDADO = "operativo_validado"


class RolUsuario(str, Enum):
    DIRECTOR_ESCUELA = "director_escuela"
    UNIDAD_PRESTADORA = "unidad_prestadora"
    COORDINADOR_S2 = "coordinador_s2"
    AUTORIDAD_S3 = "autoridad_s3"
    AUDITOR_S3_STAR = "auditor_s3_star"
    USUARIO_CONSULTA = "usuario_consulta"


class EstadoRequerimiento(str, Enum):
    PENDIENTE = "pendiente"
    ENVIADO = "enviado"
    RESPONDIDO = "respondido"
    CERRADO = "cerrado"


class FactibilidadDocente(str, Enum):
    CONFIRMADO = "confirmado"
    CONDICIONADO = "condicionado"
    NO_FACTIBLE = "no_factible"


class EstadoDisponibilidad(str, Enum):
    PROPUESTA = "propuesta"
    CONFIRMADA = "confirmada"


class EstadoVersionHorario(str, Enum):
    BORRADOR = "borrador"
    EN_REVISION = "en_revision"
    VALIDADO = "validado"
    APROBADO = "aprobado"
    PUBLICADO = "publicado"


class SeveridadConflicto(str, Enum):
    BLOQUEANTE = "bloqueante"
    CONDICIONADA = "condicionada"
    ADVERTENCIA = "advertencia"


class EstadoConflicto(str, Enum):
    ABIERTO = "abierto"
    EN_CONCILIACION = "en_conciliacion"
    RESUELTO = "resuelto"
    ELEVADO_S3 = "elevado_s3"


class NivelAlerta(str, Enum):
    S2 = "S2"
    S3 = "S3"
    S5 = "S5"


class EstadoAlerta(str, Enum):
    ABIERTA = "abierta"
    ELEVADA = "elevada"
    RESUELTA = "resuelta"
    CERRADA = "cerrada"


@dataclass(frozen=True)
class BloqueHorarioConfig:
    numero: int
    etiqueta: str
    inicio: str  # "HH:MM"
    fin: str     # "HH:MM"


# Canonical ULS 14-block structure (45 mins each)
BLOQUES_ULS: List[BloqueHorarioConfig] = [
    BloqueHorarioConfig(1, "[01] 08:00 - 08:45", "08:00", "08:45"),
    BloqueHorarioConfig(2, "[02] 08:45 - 09:30", "08:45", "09:30"),
    BloqueHorarioConfig(3, "[03] 09:45 - 10:30", "09:45", "10:30"),
    BloqueHorarioConfig(4, "[04] 10:30 - 11:15", "10:30", "11:15"),
    BloqueHorarioConfig(5, "[05] 11:30 - 12:15", "11:30", "12:15"),
    BloqueHorarioConfig(6, "[06] 12:15 - 13:00", "12:15", "13:00"),
    BloqueHorarioConfig(7, "[07] 14:30 - 15:15", "14:30", "15:15"),
    BloqueHorarioConfig(8, "[08] 15:15 - 16:00", "15:15", "16:00"),
    BloqueHorarioConfig(9, "[09] 16:15 - 17:00", "16:15", "17:00"),
    BloqueHorarioConfig(10, "[10] 17:00 - 17:45", "17:00", "17:45"),
    BloqueHorarioConfig(11, "[11] 18:00 - 18:45", "18:00", "18:45"),
    BloqueHorarioConfig(12, "[12] 18:45 - 19:30", "18:45", "19:30"),
    BloqueHorarioConfig(13, "[13] 19:30 - 20:15", "19:30", "20:15"),
    BloqueHorarioConfig(14, "[14] 20:15 - 21:00", "20:15", "21:00"),
]


@dataclass
class IntervaloTiempo:
    dia: str  # "LUNES", "MARTES", ...
    inicio: str  # "HH:MM"
    fin: str     # "HH:MM"

    def solapa_con(self, otro: "IntervaloTiempo") -> bool:
        """Determina si dos intervalos en el mismo día se solapan en [inicio, fin).
        Nota: [08:00, 09:30) y [09:30, 11:00) NO se solapan.
        """
        if self.dia.upper() != otro.dia.upper():
            return False
        return max(self.inicio, otro.inicio) < min(self.fin, otro.fin)
