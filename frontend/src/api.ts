import {
  Escuela, Asignatura, SolicitudDocente, SesionGrilla, Conflicto, VersionHorario, KpiData,
  AlertaAlgedonicaData, ProgramacionEstado, RolUsuario, FiltrosKpi, Periodo, AvisoCambio,
  ComparacionVersion, SesionUsuario
} from './types';

// Ruta relativa: en local la resuelve el proxy de Vite (vite.config.ts) y en internet el mismo servidor.
const BASE_URL = '/api';

// Modo demostración: el rol viaja en X-Rol. Modo autenticado: viaja el token y el servidor
// toma el rol de la sesión (ignora X-Rol).
let rolActivo: RolUsuario = 'coordinador_s2';
let token: string | null = null;

export const setRolApi = (rol: RolUsuario) => {
  rolActivo = rol;
};
export const setTokenApi = (t: string | null) => {
  token = t;
};

const cabeceras = (): Record<string, string> => {
  const h: Record<string, string> = { 'X-Rol': rolActivo };
  if (token) h.Authorization = `Bearer ${token}`;
  return h;
};

const get = async (path: string) => {
  const res = await fetch(`${BASE_URL}${path}`, { headers: cabeceras() });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
  return data;
};

const post = async (path: string, body?: unknown) => {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...cabeceras() },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Error ${res.status}`);
  }
  return data;
};

const query = (f: Record<string, string | number | undefined>) => {
  const p = Object.entries(f).filter(([, v]) => v !== undefined && v !== '');
  return p.length ? '?' + p.map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`).join('&') : '';
};

export const api = {
  login: (username: string, password: string): Promise<SesionUsuario> => post('/auth/login', { username, password }),

  getEscuelas: (): Promise<Escuela[]> => get('/escuelas'),

  getPeriodos: (): Promise<Periodo[]> => get('/periodos'),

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

  compararVersion: (propuestaId: number): Promise<ComparacionVersion> => get(`/versiones/${propuestaId}/comparar`),

  avanzarVersion: (propuesta_id: number, nuevo_estado: string, autorizado_por: string, fundamento?: string): Promise<any> =>
    post('/versiones/avanzar-estado', { propuesta_id, nuevo_estado, autorizado_por, fundamento }),

  getProgramacion: (): Promise<ProgramacionEstado> => get('/programacion?periodo_id=1'),

  publicarProgramacion: (autorizado_por: string): Promise<any> =>
    post('/programacion/publicar', { periodo_id: 1, autorizado_por }),

  getAvisos: (): Promise<AvisoCambio[]> => get('/avisos'),

  getKpi: (filtros: FiltrosKpi = {}): Promise<KpiData> => get('/kpi' + query({ ...filtros })),

  getAlgedonico: (): Promise<AlertaAlgedonicaData> => get('/algedonico'),

  escalarAlgedonico: (alerta_id?: number): Promise<any> => post('/algedonico/escalar', { alerta_id }),

  alertaDirectaS5: (alerta_id?: number, motivo?: string): Promise<any> =>
    post('/algedonico/directo-s5', { alerta_id, motivo }),

  recibirAlerta: (alerta_id?: number): Promise<any> => post('/algedonico/recibir', { alerta_id }),

  cerrarAlerta: (alerta_id: number | undefined, decision: string, motivo?: string): Promise<any> =>
    post('/algedonico/cerrar', { alerta_id, decision, motivo }),

  ejecutarCasoDemo: (): Promise<any> => post('/demo/ejecutar-caso'),
};
