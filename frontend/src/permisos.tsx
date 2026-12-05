import React, { createContext, useContext } from 'react';
import { Lock } from 'lucide-react';
import { RolUsuario } from './types';

// Matriz de permisos (Informe 3, Tabla 16). El servidor aplica la misma matriz en cada
// operación de escritura (backend/app/api/routes.py, PERMISOS_POR_ACCION); aquí solo se usa
// para no mostrar botones que el rol no puede usar.
export type Accion =
  | 'emitir_solicitud'
  | 'responder_solicitud'
  | 'conciliar_conflicto'
  | 'generar_grilla'
  | 'ejecutar_caso_demo'
  | 'enviar_revision_validar'
  | 'aprobar_version'
  | 'publicar_programacion'
  | 'escalar_alerta'
  | 'alerta_directa_s5'
  | 'recibir_cerrar_alerta'
  | 'importar_datos';

const MATRIZ: Record<Accion, RolUsuario[]> = {
  emitir_solicitud: ['director_escuela'],
  responder_solicitud: ['unidad_prestadora'],
  conciliar_conflicto: ['coordinador_s2', 'autoridad_s3'],
  generar_grilla: ['coordinador_s2'],
  ejecutar_caso_demo: ['coordinador_s2', 'autoridad_s3'],
  enviar_revision_validar: ['coordinador_s2'],
  aprobar_version: ['autoridad_s3'],
  publicar_programacion: ['autoridad_s3'],
  escalar_alerta: ['coordinador_s2', 'autoridad_s3'],
  alerta_directa_s5: ['director_escuela', 'unidad_prestadora', 'coordinador_s2', 'autoridad_s3'],
  recibir_cerrar_alerta: ['politica_s5'],
  importar_datos: ['coordinador_s2'],
};

export const ETIQUETA_ROL: Record<RolUsuario, string> = {
  director_escuela: 'Director Escuela Ing. Civil (S1)',
  unidad_prestadora: 'Jefe Depto. Prestador',
  coordinador_s2: 'Coordinador Horario (S2)',
  autoridad_s3: 'Autoridad Facultativa (S3)',
  politica_s5: 'Consejo de Facultad (S5)',
  auditor_s3_star: 'Auditor de Calidad (S3*)',
  usuario_consulta: 'Estudiante / Consulta',
};

export const puede = (rol: RolUsuario, accion: Accion) => MATRIZ[accion].includes(rol);

export const esSoloLectura = (rol: RolUsuario) => rol === 'usuario_consulta' || rol === 'auditor_s3_star';

export const RolContext = createContext<RolUsuario>('coordinador_s2');
export const useRol = () => useContext(RolContext);

/** Aviso que reemplaza a un botón cuando el rol activo no puede ejecutar la acción. */
export const SinPermiso: React.FC<{ accion: Accion; compacto?: boolean }> = ({ accion, compacto }) => {
  const autorizados = MATRIZ[accion].map((r) => ETIQUETA_ROL[r]).join(', ');
  return (
    <span
      className={`inline-flex items-center gap-1 text-slate-500 bg-slate-100 border border-slate-200 rounded font-medium ${
        compacto ? 'text-[9px] px-1.5 py-0.5' : 'text-[10px] px-2 py-1'
      }`}
      title={`Solo: ${autorizados}`}
    >
      <Lock className={compacto ? 'w-2.5 h-2.5' : 'w-3 h-3'} />
      {compacto ? 'Sin permiso' : `Solo ${autorizados}`}
    </span>
  );
};

/** Banda informativa para los roles de solo consulta. */
export const AvisoSoloLectura: React.FC = () => {
  const rol = useRol();
  if (!esSoloLectura(rol)) return null;
  return (
    <div className="bg-slate-100 border border-slate-300 text-slate-700 text-xs p-2.5 rounded-lg flex items-center gap-2">
      <Lock className="w-4 h-4 text-slate-500" />
      <span>
        Está navegando como <strong>{ETIQUETA_ROL[rol]}</strong>: acceso de solo consulta. Las acciones administrativas
        no se muestran y el servidor las rechaza si se intentan.
      </span>
    </div>
  );
};
