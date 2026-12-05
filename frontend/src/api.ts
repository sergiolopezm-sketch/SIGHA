import {
  Escuela, Asignatura, SolicitudDocente, SesionGrilla,
  Conflicto, VersionHorario, KpiData, AlertaAlgedonicaData, ProgramacionEstado, RolUsuario
} from './types';

// Ruta relativa: en local la resuelve el proxy de Vite (vite.config.ts) y en internet el mismo servidor.
const BASE_URL = '/api';

// Rol activo: viaja en la cabecera X-Rol y el servidor lo verifica en cada acción de escritura.
let rolActivo: RolUsuario = 'coordinador_s2';
export const setRolApi = (rol: RolUsuario) => {
  rolActivo = rol;
};

const get = async (path: string) => {
  const res = await fetch(`${BASE_URL}${path}`, { headers: { 'X-Rol': rolActivo } });
  return res.json();
};

const post = async (path: string, body?: unknown) => {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Rol': rolActivo },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Error ${res.status}`);
  }
  return data;
};

export const api = {
  getEscuelas: (): Promise<Escuela[]> => get('/escuelas'),

  getAsignaturas: (nivel?: number): Promise<Asignatura[]> =>
    get(nivel ? `/asignaturas?nivel=${nivel}` : '/asignaturas'),

  getSolicitudes: (): Promise<SolicitudDocente[]> => get('/solicitudes'),

  crearSolicitud: (data: any): Promise<any> => post('/solicitudes', data),

  responderSolicitud: (data: any): Promise<any> => post('/respuestas', data),

  getGrilla: (nivel?: number): Promise<SesionGrilla[]> =>
    get(nivel ? `/grilla?nivel=${nivel}` : '/grilla'),

  getConflictos: (): Promise<Conflicto[]> => get('/grilla/conflictos'),

  conciliarConflicto: (data: any): Promise<any> => post('/grilla/conciliar', data),

  generarNivel: (nivel: number = 10): Promise<any> =>
    post('/grilla/generar-nivel', { periodo_id: 1, nivel }),

  getVersiones: (): Promise<VersionHorario[]> => get('/versiones'),

  avanzarVersion: (propuesta_id: number, nuevo_estado: string, autorizado_por: string, fundamento?: string): Promise<any> =>
    post('/versiones/avanzar-estado', { propuesta_id, nuevo_estado, autorizado_por, fundamento }),

  getProgramacion: (): Promise<ProgramacionEstado> => get('/programacion?periodo_id=1'),

  publicarProgramacion: (autorizado_por: string): Promise<any> =>
    post('/programacion/publicar', { periodo_id: 1, autorizado_por }),

  getKpi: (): Promise<KpiData> => get('/kpi'),

  getAlgedonico: (): Promise<AlertaAlgedonicaData> => get('/algedonico'),

  escalarAlgedonico: (): Promise<any> => post('/algedonico/escalar'),

  alertaDirectaS5: (motivo?: string): Promise<any> =>
    post('/algedonico/directo-s5', motivo ? { motivo } : {}),

  ejecutarCasoDemo: (): Promise<any> => post('/demo/ejecutar-caso'),
};
