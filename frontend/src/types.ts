export type RolUsuario = 
  | 'director_escuela'
  | 'unidad_prestadora'
  | 'coordinador_s2'
  | 'autoridad_s3'
  | 'politica_s5'
  | 'auditor_s3_star'
  | 'usuario_consulta';

export interface Escuela {
  id: number;
  nombre: string;
  estado: string;
  vigencia: boolean;
  es_focal: boolean;
  director_alias: string;
}

export interface Asignatura {
  id: number;
  codigo: string;
  nombre: string;
  nivel: number;
  horas_teoria: number;
  horas_lab: number;
  creditos: number;
  obligatoria: boolean;
  modalidad: string;
  regimen: string;
  periodicidad: 'Anual' | 'Semestral';
  requisito_original: string | null;
  requisito_nivel: number | null;
  prerrequisitos: string[];
  fuente: string | null;
  obligatoria_origen: string;
  prestador_origen: string;
  unidad_prestadora_id: number | null;
  prestador_nombre: string;
  estado_solicitud: string;
  requerimiento_id: number | null;
  clase_dato: string;
}

export interface SolicitudDocente {
  id: number;
  asignatura_codigo: string;
  asignatura_nombre: string;
  nivel: number;
  prestador_id: number;
  prestador_nombre: string;
  horas_teoria: number;
  horas_lab: number;
  secciones_estimadas: number;
  cupo_estimado: number;
  fecha_limite: string;
  estado: string;
  factibilidad: string;
  docente_sugerido: string;
  clase_dato: string;
}

export interface SesionGrilla {
  id: number;
  propuesta_id: number;
  version_horario: number;
  estado_version: string;
  seccion_id: number;
  seccion_numero: number;
  cupo: number;
  asignatura_id: number;
  asignatura_codigo: string;
  asignatura_nombre: string;
  nivel: number;
  es_obligatoria: boolean;
  tipo_sesion: string;
  dia: string;
  bloque_inicio: number;
  bloque_fin: number;
  hora_inicio: string;
  hora_fin: string;
  docente_id: number | null;
  docente_alias: string;
  sala_id: number | null;
  sala_codigo: string;
  sala_capacidad: number;
  clase_dato: string;
}

export interface AlternativaConflicto {
  tipo: string;
  descripcion: string;
  sala_id?: number;
  sala_codigo?: string;
  dia?: string;
  bloque_inicio?: number;
  bloque_fin?: number;
  hora_inicio?: string;
  hora_fin?: string;
  advertencias?: string[];
}

export interface Conflicto {
  regla_codigo: string;
  nombre_regla: string;
  severidad: 'bloqueante' | 'condicionada' | 'advertencia';
  recursos_involucrados: string;
  sesiones_involucradas: string;
  dia: string;
  bloque_rango: string;
  descripcion: string;
  responsable: string;
  sesion_objetivo_id: number | null;
  secciones_ids: number[];
  alternativas: AlternativaConflicto[];
}

export interface ProgramacionResumen {
  id: number;
  periodo: string;
  numero_version: number;
  vigente: boolean;
  publicada_por: string;
  fundamento: string | null;
  total_secciones: number;
  fecha_publicacion: string;
}

export interface ProgramacionEstado {
  periodo: string;
  vigente: ProgramacionResumen | null;
  historial: ProgramacionResumen[];
  secciones_totales: number;
  secciones_aprobadas: number;
  versiones_nuevas_aprobadas: number;
  secciones_pendientes: string[];
  bloqueantes_abiertos: number;
  puede_publicar: boolean;
}

export interface VersionHorario {
  propuesta_id: number;
  numero_version: number;
  estado: 'borrador' | 'en_revision' | 'validado' | 'aprobado' | 'publicado';
  es_vigente: boolean;
  periodo: string;
  asignatura_codigo: string;
  asignatura_nombre: string;
  seccion_numero: number;
  cupo: number;
  fecha_creacion: string;
  clase_dato: string;
}

export interface Kpi {
  id: string;
  nombre: string;
  formula: string;
  numerador: number | null;
  denominador: number | null;
  valor: number | null;
  meta: number | null;
  sentido: 'max' | 'min' | 'revisar';
  estado: 'cumple' | 'incumple' | 'nc' | 'revisar';
  motivo_nc: string | null;
  detalle: string[];
  clase_dato: string;
  corte: string;
  version_formula: string;
  frecuencia: string;
  umbral: string;
  actuacion: string;
}

export interface KpiData {
  filtros: { escuela_id: number | null; periodo_id: number | null; corte: string };
  diagnostico: {
    fuente: string;
    nota: string;
    indicadores: { id: string; nombre: string; numerador: number; denominador: number; valor: number }[];
  };
  kpis: Kpi[];
  complementarios: { id: string; nombre: string; estado: string; motivo_nc: string }[];
  aviso: string;
}

export interface FiltrosKpi {
  escuela_id?: number;
  periodo_id?: number;
  corte?: string;
}

export interface Periodo {
  id: number;
  etiqueta: string;
}

export interface AvisoCambio {
  id: number;
  mensaje: string;
  destino: string;
  fecha: string;
}

export interface SesionDescrita {
  tipo: string;
  dia: string;
  bloques: string;
  horario: string;
  docente: string;
  sala: string;
  cupo: number;
}

export interface ComparacionVersion {
  asignatura: string;
  seccion: number;
  version_anterior: { numero: number; estado: string };
  version_nueva: { numero: number; estado: string };
  antes: SesionDescrita[];
  despues: SesionDescrita[];
  diferencias: { sesion: number; campo: string; antes: string | number | null; despues: string | number | null }[];
  cambio_bloque: boolean;
  motivo: { fecha: string; actor: string; motivo: string }[];
  autorizacion: { autoridad: string; rol: string; fundamento: string; fecha: string } | null;
}

export interface SesionUsuario {
  token: string;
  username: string;
  rol: RolUsuario;
  alias: string;
}

export interface AlertaAlgedonicaData {
  activo: boolean;
  id?: number;
  asignatura_nombre?: string;
  nivel?: number;
  motivo?: string;
  nivel_actual?: string;
  via?: 'escalamiento_ordinario' | 'alerta_directa_s5';
  asignatura_codigo?: string;
  periodo?: string;
  regla_disparo?: string;
  decision_tomada?: string | null;
  fecha_recepcion?: string | null;
  recibida_por?: string | null;
  fecha_cierre?: string | null;
  motivo_cierre?: string | null;
  abiertas?: number;
  responsable?: string;
  estado?: string;
  alternativas_examinadas?: string;
  fecha_disparo?: string;
  mensaje?: string;
}
