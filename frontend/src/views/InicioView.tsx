import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { KpiData, AlertaAlgedonicaData, AvisoCambio } from '../types';
import { BloqueDiagnostico, GrillaKpis } from '../components/KpiTablero';
import {
  Calendar, AlertOctagon, CheckCircle2, Clock,
  ArrowRight, ShieldCheck, HelpCircle, Activity, PlayCircle, Bell
} from 'lucide-react';

interface InicioViewProps {
  onNavegar: (vista: string) => void;
  alerta: AlertaAlgedonicaData | null;
}

export const InicioView: React.FC<InicioViewProps> = ({ onNavegar, alerta }) => {
  const [kpi, setKpi] = useState<KpiData | null>(null);
  const [cargando, setCargando] = useState(true);
  const [avisos, setAvisos] = useState<AvisoCambio[]>([]);

  useEffect(() => {
    api.getKpi().then(setKpi).catch(() => setKpi(null)).finally(() => setCargando(false));
    api.getAvisos().then(setAvisos).catch(() => setAvisos([]));
  }, []);

  return (
    <div className="space-y-6">
      {/* Encabezado con paleta oficial ULS */}
      <div className="bg-gradient-to-r from-[#002447] via-[#003366] to-[#002b49] text-white p-6 rounded-xl shadow-sm border-l-4 border-[#c8102e] flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="text-xs uppercase tracking-wider text-blue-200 font-semibold mb-1 flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-[#c8102e]" />
            <span>Facultad de Ingeniería · Escuela de Ingeniería Civil</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight">
            Sistema de Planificación y Asignación de Horarios Académicos (SIGHA)
          </h1>
          <p className="text-slate-200 text-sm mt-1 max-w-2xl leading-relaxed">
            Plataforma integral basada en el Modelo de Sistema Viable (Stafford Beer). Coordina el circuito formal: demanda curricular de Escuela (S1) → respuesta y disponibilidad docente de Departamentos prestadores → conciliación horaria anti-conflictos (S2) → validación y publicación oficial (S3/S5).
          </p>
        </div>
        <div className="flex gap-2 flex-wrap">
          <button
            onClick={() => onNavegar('grilla')}
            className="flex items-center space-x-2 bg-[#c8102e] hover:bg-[#9b0d23] text-white text-xs font-bold px-4 py-2.5 rounded-lg shadow transition"
          >
            <Calendar className="w-4 h-4" />
            <span>Ir a Grilla Semanal (S2)</span>
          </button>
          <button
            onClick={() => onNavegar('msv')}
            className="flex items-center space-x-2 bg-[#001c38] hover:bg-[#00284d] text-slate-200 text-xs font-semibold px-4 py-2.5 rounded-lg border border-blue-800/80 transition"
          >
            <Activity className="w-4 h-4" />
            <span>Ver Mapa MSV (Beer)</span>
          </button>
        </div>
      </div>

      {/* Alerta Algedónica si está activa */}
      {alerta && alerta.activo && (
        <div className="bg-red-50 border-l-4 border-red-600 p-4 rounded-r-xl shadow-sm flex items-start justify-between">
          <div className="flex items-start space-x-3">
            <AlertOctagon className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <div>
              <div className="text-sm font-bold text-red-900 flex items-center gap-2">
                Canal Algedónico Activo ({alerta.nivel_actual}) · Alerta Crítica de Programación
                <span className="text-[10px] bg-red-200 text-red-900 px-2 py-0.5 rounded font-mono font-bold">
                  RF13
                </span>
              </div>
              <p className="text-xs text-red-800 mt-1">
                <strong>Asignatura:</strong> {alerta.asignatura_nombre} ({alerta.nivel}º Semestre). {alerta.motivo}
              </p>
              <div className="text-[11px] text-red-700 mt-1">
                Responsable actual de resolución: <strong>{alerta.responsable}</strong>
              </div>
            </div>
          </div>
          <button
            onClick={() => onNavegar('algedonico')}
            className="bg-red-600 hover:bg-red-700 text-white text-xs font-bold px-3 py-1.5 rounded shadow transition flex-shrink-0"
          >
            Abrir Expediente →
          </button>
        </div>
      )}

      {/* Avisos de cambios publicados (RF10) */}
      {avisos.length > 0 && (
        <div className="bg-blue-50 border border-blue-200 p-4 rounded-xl text-xs text-blue-950 space-y-1">
          <div className="font-bold flex items-center gap-1.5"><Bell className="w-4 h-4" /> Avisos de cambio de horario</div>
          {avisos.slice(0, 5).map((a) => (
            <div key={a.id}>{a.fecha} · {a.mensaje}</div>
          ))}
        </div>
      )}

      {kpi && <BloqueDiagnostico data={kpi} />}

      {/* KPI Operativos del Sistema (K3 a K7) */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
              Indicadores operativos K3–K7 (todas las escuelas)
            </h2>
            <p className="text-xs text-slate-500">
              Calculados desde los registros. Filtros por escuela, período y corte en "Indicadores y Analítica".
            </p>
          </div>
          <button onClick={() => onNavegar('kpi')} className="text-xs text-blue-700 font-semibold">Ver tablero →</button>
        </div>
        {cargando ? (
          <div className="p-8 text-center text-slate-400 text-xs">Cargando métricas del sistema...</div>
        ) : kpi ? <GrillaKpis data={kpi} compacta /> : null}
      </div>

      {/* Circuito de Gobernanza Horaria (Los 5 Subsistemas) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center space-x-2 text-blue-700 text-xs font-bold">
              <span className="bg-blue-100 text-blue-800 px-2 py-0.5 rounded">S1 · Demanda</span>
              <span>Planificación Curricular</span>
            </div>
            <h3 className="text-sm font-bold text-slate-900 mt-2">59 Asignaturas Documentales</h3>
            <p className="text-xs text-slate-600 mt-1">
              La Escuela de Ingeniería Civil identifica las asignaturas a dictar en el período e inicia el circuito emitiendo solicitudes a los departamentos prestadores.
            </p>
          </div>
          <button
            onClick={() => onNavegar('catalogo')}
            className="mt-4 flex items-center text-xs font-semibold text-blue-600 hover:text-blue-800"
          >
            Ver Catálogo y Requerimientos <ArrowRight className="w-3.5 h-3.5 ml-1" />
          </button>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center space-x-2 text-emerald-700 text-xs font-bold">
              <span className="bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded">S2 · Coordinación</span>
              <span>Grilla y Detector H01–H08</span>
            </div>
            <h3 className="text-sm font-bold text-slate-900 mt-2">Conciliación de Conflictos</h3>
            <p className="text-xs text-slate-600 mt-1">
              Motor puro en memoria que previene cruces de docentes (H01), aulas (H02), laboratorios (H03), déficit de aforo (H05) y colisiones de cohorte (H06).
            </p>
          </div>
          <button
            onClick={() => onNavegar('grilla')}
            className="mt-4 flex items-center text-xs font-semibold text-emerald-600 hover:text-emerald-800"
          >
            Abrir Grilla de Coordinación <ArrowRight className="w-3.5 h-3.5 ml-1" />
          </button>
        </div>

        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center space-x-2 text-purple-700 text-xs font-bold">
              <span className="bg-purple-100 text-purple-800 px-2 py-0.5 rounded">S3 · Control & S3*</span>
              <span>Versiones y Auditoría</span>
            </div>
            <h3 className="text-sm font-bold text-slate-900 mt-2">Ciclo de Estados Excluyentes</h3>
            <p className="text-xs text-slate-600 mt-1">
              Transición formal: <em>Borrador → En revisión → Validado → Aprobado → Publicado</em>. Muestreo piloto del 10% de modificaciones sobre horarios oficiales.
            </p>
          </div>
          <button
            onClick={() => onNavegar('versiones')}
            className="mt-4 flex items-center text-xs font-semibold text-purple-600 hover:text-purple-800"
          >
            Ver Control de Versiones <ArrowRight className="w-3.5 h-3.5 ml-1" />
          </button>
        </div>
      </div>
    </div>
  );
};
