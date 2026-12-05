import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { KpiData, AlertaAlgedonicaData } from '../types';
import {
  Calendar, AlertOctagon, CheckCircle2, Clock,
  ArrowRight, ShieldCheck, HelpCircle, Activity, PlayCircle
} from 'lucide-react';

interface InicioViewProps {
  onNavegar: (vista: string) => void;
  alerta: AlertaAlgedonicaData | null;
}

export const InicioView: React.FC<InicioViewProps> = ({ onNavegar, alerta }) => {
  const [kpi, setKpi] = useState<KpiData | null>(null);
  const [cargando, setCargando] = useState(true);

  useEffect(() => {
    api.getKpi().then(data => {
      setKpi(data);
      setCargando(false);
    });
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

      {/* Tarjeta SEPARADA: Antecedentes del Diagnóstico (K1 y K2) */}
      <div className="bg-amber-50/70 border border-amber-200 p-5 rounded-xl">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center space-x-2">
            <HelpCircle className="w-4 h-4 text-amber-700" />
            <h2 className="text-xs font-bold text-amber-900 uppercase tracking-wider">
              Antecedentes del Diagnóstico (Encuesta Exploratoria Estudiantil)
            </h2>
          </div>
          <span className="text-[11px] text-amber-800 bg-amber-100 border border-amber-300 px-2 py-0.5 rounded font-medium">
            Muestra voluntaria no probabilística (n = 29) · No se mezcla con series operativas
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-white p-4 rounded-lg border border-amber-200 shadow-xs">
            <div className="text-xs text-slate-500 font-medium">K1 · Choques Horarios Percibidos</div>
            <div className="text-2xl font-black text-amber-700 mt-1">
              62.1 % <span className="text-xs font-semibold text-slate-500">(18 de 29 estudiantes)</span>
            </div>
            <p className="text-[11px] text-slate-600 mt-1 leading-snug">
              Estudiantes que reportaron haber experimentado topes de asignaturas durante su permanencia en la carrera. Fuente: Diagnóstico preliminar del informe.
            </p>
          </div>

          <div className="bg-white p-4 rounded-lg border border-amber-200 shadow-xs">
            <div className="text-xs text-slate-500 font-medium">K2 · Cambios Horarios Percibidos</div>
            <div className="text-2xl font-black text-amber-700 mt-1">
              55.2 % <span className="text-xs font-semibold text-slate-500">(16 de 29 estudiantes)</span>
            </div>
            <p className="text-[11px] text-slate-600 mt-1 leading-snug">
              Estudiantes que experimentaron modificaciones sobre los horarios publicados en semestres previos.
            </p>
          </div>
        </div>
      </div>

      {/* KPI Operativos del Sistema (K3 a K7) */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
              Indicadores Operativos del Proceso Horario (K3 – K7 · S4)
            </h2>
            <p className="text-xs text-slate-500">
              Calculados en tiempo real sobre las propuestas, conciliaciones y versiones vigentes del período 2026-1.
            </p>
          </div>
          <div className="text-xs text-slate-400">
            Corte: {kpi ? kpi.fecha_corte : 'Calculando...'}
          </div>
        </div>

        {cargando ? (
          <div className="p-8 text-center text-slate-400 text-xs">Cargando métricas del sistema...</div>
        ) : kpi ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            {Object.entries(kpi.kpis_operativos).map(([key, item]) => (
              <div key={key} className="bg-slate-50 p-3.5 rounded-lg border border-slate-200 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between text-[11px] text-slate-600 font-semibold">
                    <span>{key}</span>
                    <span className="text-[9px] bg-slate-200 text-slate-700 px-1.5 py-0.5 rounded">
                      {item.numerador}/{item.denominador}
                    </span>
                  </div>
                  <div className="text-xs font-medium text-slate-700 mt-1 truncate" title={item.nombre}>
                    {item.nombre}
                  </div>
                </div>

                <div className="mt-3">
                  <div className="text-xl font-black text-blue-900">
                    {item.valor !== 'No calculable' ? `${item.valor} ${item.unidad}` : 'No calculable'}
                  </div>
                  <div className="text-[10px] text-slate-500 mt-0.5 leading-tight line-clamp-2" title={item.interpretacion}>
                    {item.interpretacion}
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : null}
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
