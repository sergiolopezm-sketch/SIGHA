export type RolUsuario = 
  | 'director_escuela'
  | 'unidad_prestadora'
  | 'coordinador_s2'
  | 'autoridad_s3'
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

export interface KpiData {
  antecedentes_diagnostico: {
    K1_choques_percibidos: {
      codigo: string;
      nombre: string;
      valor: number;
      unidad: string;
      numerador: number;
      denominador: number;
      fuente: string;
      nota: string;
    };
    K2_cambios_percibidos: {
      codigo: string;
      nombre: string;
      valor: number;
      unidad: string;
      numerador: number;
      denominador: number;
      fuente: string;
      nota: string;
    };
  };
  kpis_operativos: Record<string, {
    nombre: string;
    valor: number | string;
    unidad: string;
    numerador: number;
    denominador: number;
    interpretacion: string;
  }>;
  fecha_corte: string;
}

export interface AlertaAlgedonicaData {
  activo: boolean;
  id?: number;
  asignatura_nombre?: string;
  nivel?: number;
  motivo?: string;
  nivel_actual?: string;
  via?: 'escalamiento_ordinario' | 'alerta_directa_s5';
  responsable?: string;
  estado?: string;
  alternativas_examinadas?: string;
  fecha_disparo?: string;
  mensaje?: string;
}
