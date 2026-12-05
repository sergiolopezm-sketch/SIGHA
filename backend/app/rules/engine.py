"""Pure Business Rules Engine for SIGHA (H01 - H08).
Zero I/O and zero database coupling. Fully unit-testable in isolation.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Tuple
from app.domain.models import IntervaloTiempo, SeveridadConflicto


@dataclass
class SesionEvaluacion:
    id: int
    propuesta_id: int
    seccion_id: int
    seccion_numero: int
    asignatura_codigo: str
    asignatura_nombre: str
    nivel_curricular: int
    es_obligatoria: bool
    tipo_sesion: str  # "Teoría", "Laboratorio", etc.
    dia: str          # "LUNES", "MARTES", etc.
    bloque_inicio: int
    bloque_fin: int
    hora_inicio: str  # "08:00"
    hora_fin: str     # "09:30"
    docente_id: Optional[int]
    docente_alias: Optional[str]
    docente_confirmado: bool
    sala_id: Optional[int]
    sala_codigo: Optional[str]
    sala_tipo: Optional[str]
    sala_capacidad: Optional[int]
    cupo_seccion: int


@dataclass
class AlternativaSugerida:
    tipo: str  # "cambio_sala", "cambio_franja", "ajuste_cupo"
    descripcion: str
    factible: bool = True


@dataclass
class ConflictoDetectado:
    regla_codigo: str  # H01 a H08
    nombre_regla: str
    severidad: str     # "bloqueante", "condicionada", "advertencia"
    recursos_involucrados: str
    sesiones_involucradas: str
    dia: str
    bloque_rango: str
    descripcion: str
    alternativas_sugeridas: List[AlternativaSugerida] = field(default_factory=list)
    responsable_resolucion: str = "Coordinador S2"
    sesiones_ids: List[int] = field(default_factory=list)  # participantes (para K3 y la tabla puente)


# Reglas cuyo choque es de horario (persona o cohorte): cambiar de sala no las resuelve.
REGLAS_SOLO_CAMBIO_HORARIO = {"H01", "H06"}
# Reglas cuyo choque es de la sala misma (aforo o tipo): cambiar solo el horario no las resuelve.
REGLAS_SOLO_CAMBIO_SALA = {"H03", "H05"}


def _intervalos_se_solapan(dia_a: str, inicio_a: str, fin_a: str,
                           dia_b: str, inicio_b: str, fin_b: str) -> bool:
    """Intervalos semiabiertos [inicio, fin).
    08:00 a 09:30 y 09:30 a 11:00 NO colisionan.
    """
    if dia_a.upper() != dia_b.upper():
        return False
    return max(inicio_a, inicio_b) < min(fin_a, fin_b)


class MotorReglasHorarias:
    def __init__(self, h06_bloqueante: bool = False, combinaciones: Optional[List[set]] = None):
        self.h06_bloqueante = h06_bloqueante
        # Combinaciones curriculares de un perfil de avance (ej. {"5081", "5102"}): sus asignaturas
        # deben poder cursarse juntas aunque sean de niveles distintos.
        self.combinaciones = [set(c) for c in (combinaciones or [])]

    def _misma_combinacion(self, a: str, b: str) -> bool:
        return any(a in c and b in c for c in self.combinaciones)

    def validar_sesiones(self, sesiones: List[SesionEvaluacion]) -> List[ConflictoDetectado]:
        conflictos: List[ConflictoDetectado] = []
        n = len(sesiones)

        # 1. Reglas binarias entre pares de sesiones (H01, H02, H06)
        for i in range(n):
            for j in range(i + 1, n):
                s1 = sesiones[i]
                s2 = sesiones[j]

                solapan = _intervalos_se_solapan(
                    s1.dia, s1.hora_inicio, s1.hora_fin,
                    s2.dia, s2.hora_inicio, s2.hora_fin
                )
                if not solapan:
                    continue

                rango_str = f"{s1.dia} {s1.hora_inicio}-{min(s1.hora_fin, s2.hora_fin)}"

                # H01: Mismo docente en dos sesiones simultáneas
                if (s1.docente_id is not None and s2.docente_id is not None and
                        s1.docente_id == s2.docente_id):
                    conflictos.append(ConflictoDetectado(
                        regla_codigo="H01",
                        nombre_regla="Colisión simultánea de docente",
                        severidad=SeveridadConflicto.BLOQUEANTE.value,
                        recursos_involucrados=f"Docente: {s1.docente_alias}",
                        sesiones_involucradas=f"{s1.asignatura_nombre} (Sec. {s1.seccion_numero}) y {s2.asignatura_nombre} (Sec. {s2.seccion_numero})",
                        dia=s1.dia,
                        bloque_rango=rango_str,
                        descripcion=f"El docente {s1.docente_alias} se encuentra asignado simultáneamente en {s1.asignatura_nombre} y {s2.asignatura_nombre}.",
                        alternativas_sugeridas=[
                            AlternativaSugerida("cambio_franja", f"Mover {s2.asignatura_nombre} a franja horaria alternativa libre del docente."),
                            AlternativaSugerida("reasignar_docente", f"Asignar otro docente disponible con confirmación del departamento prestador.")
                        ],
                        responsable_resolucion="Coordinador S2 / Prestador",
                        sesiones_ids=[s1.id, s2.id]
                    ))

                # H02: Misma sala en dos sesiones simultáneas
                if (s1.sala_id is not None and s2.sala_id is not None and
                        s1.sala_id == s2.sala_id):
                    conflictos.append(ConflictoDetectado(
                        regla_codigo="H02",
                        nombre_regla="Superposición de uso de sala",
                        severidad=SeveridadConflicto.BLOQUEANTE.value,
                        recursos_involucrados=f"Sala: {s1.sala_codigo}",
                        sesiones_involucradas=f"{s1.asignatura_nombre} (Sec. {s1.seccion_numero}) y {s2.asignatura_nombre} (Sec. {s2.seccion_numero})",
                        dia=s1.dia,
                        bloque_rango=rango_str,
                        descripcion=f"La sala {s1.sala_codigo} tiene dos sesiones programadas en el mismo horario.",
                        alternativas_sugeridas=[
                            AlternativaSugerida("cambio_sala", f"Reubicar una de las secciones a otra sala compatible disponible."),
                            AlternativaSugerida("cambio_franja", f"Mover {s2.asignatura_nombre} al día siguiente o franja contigua.")
                        ],
                        responsable_resolucion="Coordinador S2",
                        sesiones_ids=[s1.id, s2.id]
                    ))

                # H06: Dos obligatorias del mismo nivel curricular que coinciden
                mismo_nivel = (s1.nivel_curricular == s2.nivel_curricular and
                               s1.es_obligatoria and s2.es_obligatoria)
                avance_mixto = self._misma_combinacion(s1.asignatura_codigo, s2.asignatura_codigo)
                if (mismo_nivel or avance_mixto) and s1.asignatura_codigo != s2.asignatura_codigo:
                    sev = (SeveridadConflicto.BLOQUEANTE.value if self.h06_bloqueante
                           else SeveridadConflicto.CONDICIONADA.value)
                    conflictos.append(ConflictoDetectado(
                        regla_codigo="H06",
                        nombre_regla="Cruce curricular de asignaturas obligatorias de cohorte",
                        severidad=sev,
                        recursos_involucrados=(f"Nivel Curricular: {s1.nivel_curricular}º Semestre" if mismo_nivel
                                               else f"Avance mixto {s1.nivel_curricular}º/{s2.nivel_curricular}º nivel"),
                        sesiones_involucradas=f"{s1.asignatura_nombre} vs {s2.asignatura_nombre}",
                        dia=s1.dia,
                        bloque_rango=rango_str,
                        descripcion=(f"Tope entre asignaturas obligatorias de {s1.nivel_curricular}º Nivel: {s1.asignatura_nombre} y {s2.asignatura_nombre}. Impide el avance regular."
                                     if mismo_nivel else
                                     f"Tope en una combinación curricular de avance mixto: {s1.asignatura_nombre} ({s1.nivel_curricular}º) y {s2.asignatura_nombre} ({s2.nivel_curricular}º) coinciden en horario. Cambiar de sala no lo resuelve: hay que mover una sesión de bloque."),
                        alternativas_sugeridas=[
                            AlternativaSugerida("cambio_franja", f"Desfasar una de las asignaturas a una franja sin colisiones para {s1.nivel_curricular}º nivel.")
                        ],
                        responsable_resolucion="Coordinador S2 / Escuela S1",
                        sesiones_ids=[s1.id, s2.id]
                    ))

        # 2. Reglas individuales por cada sesión (H03, H04, H05, Validación docente)
        for s in sesiones:
            # Validación: docente asignado pero no confirmado por el prestador
            if s.docente_id is not None and not s.docente_confirmado:
                conflictos.append(ConflictoDetectado(
                    regla_codigo="H_DOC_NO_CONF",
                    nombre_regla="Docente propuesto sin confirmación de la unidad prestadora",
                    severidad=SeveridadConflicto.BLOQUEANTE.value,
                    recursos_involucrados=f"Docente: {s.docente_alias or 'Sin confirmar'}",
                    sesiones_involucradas=f"{s.asignatura_nombre} (Sec. {s.seccion_numero})",
                    dia=s.dia,
                    bloque_rango=f"Bloques [{s.bloque_inicio:02d}-{s.bloque_fin:02d}]",
                    descripcion=f"La asignación del docente {s.docente_alias} se encuentra en estado 'Propuesta' y aún no ha sido confirmada formalmente por el Departamento prestador.",
                    alternativas_sugeridas=[
                        AlternativaSugerida("esperar_confirmacion", "Solicitar confirmación formal de disponibilidad a la unidad prestadora.")
                    ],
                    responsable_resolucion="Unidad Prestadora / Escuela",
                    sesiones_ids=[s.id]
                ))

            # H03: Incompatibilidad de tipo de sala (Laboratorio requerido en aula teórica)
            if s.tipo_sesion == "Laboratorio" and s.sala_tipo and "Laboratorio" not in s.sala_tipo:
                conflictos.append(ConflictoDetectado(
                    regla_codigo="H03",
                    nombre_regla="Incompatibilidad técnica de aula / laboratorio",
                    severidad=SeveridadConflicto.BLOQUEANTE.value,
                    recursos_involucrados=f"Sala: {s.sala_codigo} ({s.sala_tipo})",
                    sesiones_involucradas=f"{s.asignatura_nombre} ({s.tipo_sesion})",
                    dia=s.dia,
                    bloque_rango=f"Bloques [{s.bloque_inicio:02d}-{s.bloque_fin:02d}]",
                    descripcion=f"La sesión requiere espacio de Laboratorio especializado, pero {s.sala_codigo} está tipificada como '{s.sala_tipo}'.",
                    alternativas_sugeridas=[
                        AlternativaSugerida("cambio_sala", "Asignar un laboratorio especializado de computación, ciencias o métodos con equipamiento apto.")
                    ],
                    responsable_resolucion="Coordinador S2",
                    sesiones_ids=[s.id]
                ))

            # H04: Actividad fuera de franja autorizada (ej. domingo o fuera de bloques 1 a 14)
            if s.bloque_inicio < 1 or s.bloque_fin > 14 or s.dia.upper() == "DOMINGO":
                conflictos.append(ConflictoDetectado(
                    regla_codigo="H04",
                    nombre_regla="Actividad fuera de franja formalmente autorizada",
                    severidad=SeveridadConflicto.CONDICIONADA.value,
                    recursos_involucrados=f"Día/Hora: {s.dia} ({s.hora_inicio}-{s.hora_fin})",
                    sesiones_involucradas=f"{s.asignatura_nombre}",
                    dia=s.dia,
                    bloque_rango=f"Bloques [{s.bloque_inicio:02d}-{s.bloque_fin:02d}]",
                    descripcion=f"La sesión se encuentra programada fuera del horario reglamentario ULS (Lunes a Sábado, bloques 01 a 14).",
                    alternativas_sugeridas=[
                        AlternativaSugerida("ajustar_horario", "Reubicar la sesión dentro de las franjas horarias institucionales estándar.")
                    ],
                    responsable_resolucion="Coordinador S2",
                    sesiones_ids=[s.id]
                ))

            # H05: Capacidad del aula insuficiente (Cupos propuestos > Capacidad utilizable).
            # Según el Informe 3 es una regla BLOQUEANTE: impide validar y publicar.
            if s.sala_capacidad is not None and s.cupo_seccion > s.sala_capacidad:
                conflictos.append(ConflictoDetectado(
                    regla_codigo="H05",
                    nombre_regla="Capacidad de aula insuficiente",
                    severidad=SeveridadConflicto.BLOQUEANTE.value,
                    recursos_involucrados=f"Sala: {s.sala_codigo} (Capacidad: {s.sala_capacidad})",
                    sesiones_involucradas=f"{s.asignatura_nombre} (Sec. {s.seccion_numero})",
                    dia=s.dia,
                    bloque_rango=f"{s.dia} {s.hora_inicio}-{s.hora_fin}",
                    descripcion=f"Cupos propuestos {s.cupo_seccion} · Capacidad de sala {s.sala_capacidad}. La sala {s.sala_codigo} tiene un déficit de {s.cupo_seccion - s.sala_capacidad} asientos.",
                    alternativas_sugeridas=[
                        AlternativaSugerida("cambio_sala", f"Reasignar a un aula con capacidad mayor o igual a {s.cupo_seccion} cupos."),
                        AlternativaSugerida("ajuste_cupo", f"Ajustar el cupo de la sección a {s.sala_capacidad} estudiantes si la demanda lo admite.")
                    ],
                    responsable_resolucion="Coordinador S2 / Dirección de Escuela",
                    sesiones_ids=[s.id]
                ))

        return conflictos

    def buscar_alternativas_compatibles(
        self,
        sesion_afectada: SesionEvaluacion,
        todas_las_sesiones: List[SesionEvaluacion],
        salas_disponibles: List[Dict[str, Any]],
        dias_posibles: List[str] = ["LUNES", "MARTES", "MIERCOLES", "JUEVES", "VIERNES"],
        bloques_posibles: List[Tuple[int, int, str, str]] = [
            (1, 2, "08:00", "09:30"),
            (3, 4, "09:45", "11:15"),
            (5, 6, "11:30", "13:00"),
            (7, 8, "14:30", "16:00"),
            (9, 10, "16:15", "17:45"),
        ],
        regla_codigo: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Busca combinaciones alternativas de sala y horario que no generen conflictos
        con las demás sesiones confirmadas.

        Los choques que dependen del horario (H01 docente y H06 tope curricular entre
        asignaturas) NO se resuelven cambiando de sala: la alternativa debe mover la
        sesión a otra franja. Para esas reglas solo se proponen cambios de horario.
        """
        alternativas_validas: List[Dict[str, Any]] = []
        solo_cambio_horario = regla_codigo in REGLAS_SOLO_CAMBIO_HORARIO

        # 1. Probar cambio de sala manteniendo día y horario (solo para choques de recurso físico)
        for sala in ([] if solo_cambio_horario else salas_disponibles):
            if sala["id"] == sesion_afectada.sala_id:
                continue
            if sesion_afectada.tipo_sesion == "Laboratorio" and "Laboratorio" not in sala.get("tipo", ""):
                continue
            if sala["capacidad"] < sesion_afectada.cupo_seccion:
                continue

            # Verificar si la sala está libre en ese bloque
            sala_ocupada = any(
                s.id != sesion_afectada.id and s.sala_id == sala["id"] and
                _intervalos_se_solapan(s.dia, s.hora_inicio, s.hora_fin,
                                      sesion_afectada.dia, sesion_afectada.hora_inicio, sesion_afectada.hora_fin)
                for s in todas_las_sesiones
            )
            if not sala_ocupada:
                alternativas_validas.append({
                    "tipo": "cambio_sala",
                    "sala_id": sala["id"],
                    "sala_codigo": sala["codigo"],
                    "dia": sesion_afectada.dia,
                    "hora_inicio": sesion_afectada.hora_inicio,
                    "hora_fin": sesion_afectada.hora_fin,
                    "descripcion": f"Cambiar a sala {sala['codigo']} (Capacidad: {sala['capacidad']}) en el mismo horario."
                })

        # 2. Probar cambio de horario manteniendo sala (no aplica a choques de aforo o tipo de sala,
        #    que siguen existiendo en cualquier horario si la sala no cambia)
        for dia in ([] if regla_codigo in REGLAS_SOLO_CAMBIO_SALA else dias_posibles):
            for b_ini, b_fin, h_ini, h_fin in bloques_posibles:
                if dia == sesion_afectada.dia and h_ini == sesion_afectada.hora_inicio:
                    continue

                # Verificar si el docente está libre en esa franja
                docente_ocupado = any(
                    s.id != sesion_afectada.id and s.docente_id == sesion_afectada.docente_id and
                    _intervalos_se_solapan(s.dia, s.hora_inicio, s.hora_fin, dia, h_ini, h_fin)
                    for s in todas_las_sesiones
                )
                if docente_ocupado:
                    continue

                # Verificar si hay choque de cohorte obligatoria
                cruce_cohorte = any(
                    s.id != sesion_afectada.id and (
                        (s.nivel_curricular == sesion_afectada.nivel_curricular and
                         s.es_obligatoria and sesion_afectada.es_obligatoria) or
                        self._misma_combinacion(s.asignatura_codigo, sesion_afectada.asignatura_codigo)
                    ) and
                    _intervalos_se_solapan(s.dia, s.hora_inicio, s.hora_fin, dia, h_ini, h_fin)
                    for s in todas_las_sesiones
                )
                if cruce_cohorte:
                    continue

                # Sala para la nueva franja: la original si es apta y está libre; si no (ej. aforo
                # insuficiente), la primera sala compatible libre. Así la alternativa no arrastra un H05.
                def sala_libre(sala_id):
                    return not any(
                        s.id != sesion_afectada.id and s.sala_id == sala_id and
                        _intervalos_se_solapan(s.dia, s.hora_inicio, s.hora_fin, dia, h_ini, h_fin)
                        for s in todas_las_sesiones
                    )

                def sala_apta(sala):
                    if sesion_afectada.tipo_sesion == "Laboratorio" and "Laboratorio" not in sala.get("tipo", ""):
                        return False
                    return sala["capacidad"] >= sesion_afectada.cupo_seccion

                original_apta = (sesion_afectada.sala_id is not None and
                                 (sesion_afectada.sala_capacidad or 0) >= sesion_afectada.cupo_seccion)
                destino = None
                if original_apta and sala_libre(sesion_afectada.sala_id):
                    destino = (sesion_afectada.sala_id, sesion_afectada.sala_codigo)
                else:
                    for sala in sorted(salas_disponibles, key=lambda x: x["capacidad"]):
                        if sala_apta(sala) and sala_libre(sala["id"]):
                            destino = (sala["id"], sala["codigo"])
                            break
                if destino:
                    alternativas_validas.append({
                        "tipo": "cambio_franja",
                        "sala_id": destino[0],
                        "sala_codigo": destino[1],
                        "dia": dia,
                        "bloque_inicio": b_ini,
                        "bloque_fin": b_fin,
                        "hora_inicio": h_ini,
                        "hora_fin": h_fin,
                        "descripcion": f"Mover al {dia} {h_ini}-{h_fin} en sala {destino[1]}."
                    })

        # 3. Validar cada alternativa contra TODAS las reglas simulando el cambio: se descartan las que
        #    dejan o crean un bloqueo en la sesión; las que dejan una regla condicionada se marcan.
        salas_por_id = {sa["id"]: sa for sa in salas_disponibles}
        revisadas: List[Dict[str, Any]] = []
        for alt in alternativas_validas:
            restantes = self.validar_alternativa(sesion_afectada, alt, todas_las_sesiones, salas_por_id)
            if any(c.severidad == "bloqueante" for c in restantes):
                continue
            alt["advertencias"] = sorted({c.regla_codigo for c in restantes})
            revisadas.append(alt)
        # Primero las que no dejan ninguna regla pendiente
        revisadas.sort(key=lambda a: len(a["advertencias"]))
        return revisadas[:5]  # Devolver hasta 5 mejores alternativas

    def validar_alternativa(self, sesion: SesionEvaluacion, alt: Dict[str, Any],
                            todas: List[SesionEvaluacion], salas_por_id: Dict[int, Dict[str, Any]]):
        """Simula aplicar la alternativa y devuelve los conflictos que seguirían afectando a la sesión."""
        from dataclasses import replace
        sala = salas_por_id.get(alt.get("sala_id"), {})
        movida = replace(
            sesion,
            dia=alt.get("dia", sesion.dia),
            bloque_inicio=alt.get("bloque_inicio", sesion.bloque_inicio),
            bloque_fin=alt.get("bloque_fin", sesion.bloque_fin),
            hora_inicio=alt.get("hora_inicio", sesion.hora_inicio),
            hora_fin=alt.get("hora_fin", sesion.hora_fin),
            sala_id=alt.get("sala_id", sesion.sala_id),
            sala_codigo=alt.get("sala_codigo", sesion.sala_codigo),
            sala_tipo=sala.get("tipo", sesion.sala_tipo),
            sala_capacidad=sala.get("capacidad", sesion.sala_capacidad),
        )
        simuladas = [movida if s.id == sesion.id else s for s in todas]
        return [c for c in self.validar_sesiones(simuladas) if sesion.id in c.sesiones_ids]
