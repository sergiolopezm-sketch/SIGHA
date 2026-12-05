import React from 'react';
import { RolUsuario, AlertaAlgedonicaData } from '../types';
import { AlertTriangle, Bell, User } from 'lucide-react';

interface HeaderProps {
  rolActual: RolUsuario;
  onCambiarRol: (rol: RolUsuario) => void;
  alertaAlgedonica: AlertaAlgedonicaData | null;
  onAbrirAlgedonico: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  rolActual,
  onCambiarRol,
  alertaAlgedonica,
  onAbrirAlgedonico,
}) => {
  const getRolLabel = (rol: RolUsuario) => {
    switch (rol) {
      case 'director_escuela': return 'Director Escuela Ing. Civil (S1)';
      case 'unidad_prestadora': return 'Jefe Depto. Prestador';
      case 'coordinador_s2': return 'Coordinador Horario (S2)';
      case 'autoridad_s3': return 'Autoridad Facultativa (S3)';
      case 'auditor_s3_star': return 'Auditor de Calidad (S3*)';
      case 'usuario_consulta': return 'Estudiante / Consulta';
      default: return rol;
    }
  };

  return (
    <header className="sticky top-0 z-40 bg-white shadow-md border-b-2 border-[#c8102e]">
      {/* 1. Barra permanente de advertencia obligatoria */}
      <div className="bg-amber-400 text-slate-950 text-xs px-4 py-1 text-center font-bold tracking-wide flex items-center justify-center gap-2 border-b border-amber-500">
        <AlertTriangle className="w-3.5 h-3.5 text-slate-950 flex-shrink-0" />
        <span>
          PROTOTIPO ACADÉMICO NO OFICIAL — Docentes, salas y autoridades son ficticios. Son reales: la planilla curricular
          documental (ICI ULS) y los resultados de la encuesta estudiantil (oct. 2026, n=29)
        </span>
      </div>

      {/* 2. Barra institucional con Paleta Oficial ULS (Azul Marino + Rojo Institucional) */}
      <div className="bg-gradient-to-r from-[#002447] via-[#003366] to-[#002447] text-white px-6 py-2.5 flex items-center justify-between">
        <div className="flex items-center space-x-4">
          {/* Escudo / Logo Oficial ULS */}
          <div className="bg-white p-1 rounded-lg shadow-sm flex items-center justify-center">
            <img
              src="/logo-uls.png"
              alt="Universidad de La Serena"
              className="h-11 w-auto object-contain"
            />
          </div>

          <div className="border-l border-blue-400/30 pl-4">
            <div className="text-[11px] uppercase tracking-wider text-blue-200 font-semibold flex items-center gap-2">
              <span>UNIVERSIDAD DE LA SERENA</span>
              <span className="w-1.5 h-1.5 rounded-full bg-[#c8102e]" />
              <span>FACULTAD DE INGENIERÍA</span>
            </div>
            <div className="text-base font-bold text-white flex items-center gap-2">
              SIGHA · Escuela de Ingeniería Civil Industrial
              <span className="text-xs font-semibold px-2 py-0.5 rounded bg-[#c8102e] text-white border border-red-400/50 shadow-2xs">
                Período 2026-1
              </span>
            </div>
          </div>
        </div>

        <div className="flex items-center space-x-4">
          {/* Alerta del Canal Algedónico (sólo visible si hay caso activo) */}
          {alertaAlgedonica && alertaAlgedonica.activo && (
            <button
              onClick={onAbrirAlgedonico}
              className="animate-pulse flex items-center space-x-2 bg-[#c8102e] hover:bg-[#9b0d23] text-white text-xs font-bold px-3 py-1.5 rounded-md shadow-md border border-red-300 transition"
              title="Haga clic para abrir el expediente algedónico de dolor organizacional"
            >
              <Bell className="w-4 h-4 text-white" />
              <span>CANAL ALGEDÓNICO ({alertaAlgedonica.nivel_actual}): 1 ASIGNATURA CRÍTICA</span>
            </button>
          )}

          {/* Selector de Perfiles / Roles */}
          <div className="flex items-center bg-[#001c38] rounded-lg px-3 py-1.5 border border-blue-800/80 text-xs shadow-inner">
            <User className="w-4 h-4 text-blue-300 mr-2" />
            <div className="mr-2">
              <div className="text-[10px] text-slate-400 uppercase tracking-wider">Rol Activo:</div>
              <div className="font-semibold text-slate-100">{getRolLabel(rolActual)}</div>
            </div>
            <select
              value={rolActual}
              onChange={(e) => onCambiarRol(e.target.value as RolUsuario)}
              className="bg-[#002b49] text-white text-xs rounded border border-blue-700 py-1 px-2 focus:outline-none focus:ring-1 focus:ring-amber-400 font-medium"
            >
              <option value="coordinador_s2">Coordinador S2 (Operación)</option>
              <option value="director_escuela">Director Escuela Civil (S1)</option>
              <option value="unidad_prestadora">Depto. Prestador</option>
              <option value="autoridad_s3">Autoridad Facultativa (S3)</option>
              <option value="auditor_s3_star">Auditor Esporádico (S3*)</option>
              <option value="usuario_consulta">Estudiante (Consulta)</option>
            </select>
          </div>
        </div>
      </div>
    </header>
  );
};
