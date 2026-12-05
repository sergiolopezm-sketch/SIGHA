import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { KpiData } from '../types';
import { BarChart3, HelpCircle, Activity, Sparkles, TrendingUp, CheckCircle } from 'lucide-react';

export const KpiView: React.FC = () => {
  const [kpi, setKpi] = useState<KpiData | null>(null);
  const [cargando, setCargando] = useState<boolean>(true);
  const [escenarioActivo, setEscenarioActivo] = useState<boolean>(false);

  useEffect(() => {
    api.getKpi().then(data => {
      setKpi(data);
      setCargando(false);
    });
  }, []);

  return (
    <div className="space-y-6">
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-indigo-100 text-indigo-800 px-2 py-0.5 rounded">
              S4 Inteligencia · RF11
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Métricas estandarizadas del informe final (K1 a K7)
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Tablero de Indicadores y Analítica de Horarios
          </h1>
        </div>

        <button
          onClick={() => setEscenarioActivo(!escenarioActivo)}
          className="flex items-center space-x-1.5 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold px-3.5 py-2 rounded-lg shadow-sm transition"
        >
          <Sparkles className="w-4 h-4" />
          <span>{escenarioActivo ? 'Ocultar Planificador S4' : 'Simular Escenario S4'}</span>
        </button>
      </div>

      {/* Planificador de Escenarios Sintéticos S4 */}
      {escenarioActivo && (
        <div className="bg-indigo-950 text-white p-5 rounded-xl border border-indigo-800 shadow-md space-y-4">
          <div className="flex items-center justify-between border-b border-indigo-800 pb-2">
            <div className="flex items-center space-x-2 text-xs font-bold uppercase tracking-wider text-indigo-200">
              <Sparkles className="w-4 h-4 text-amber-400" />
              <span>S4 Planificador de Escenarios Prospectivos (Período 2026-2 Simulado)</span>
            </div>
            <span className="text-[10px] bg-indigo-800 px-2 py-0.5 rounded text-indigo-200 font-mono">
              Resultado de simulación
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="p-3 bg-indigo-900/60 rounded-lg border border-indigo-700">
              <div className="text-indigo-300 font-semibold">Tasa de Ocupación Aulas Proyectada</div>
              <div className="text-2xl font-bold text-white mt-1">74.8 %</div>
              <p className="text-[10px] text-indigo-200 mt-1">Estimación considerando oferta de 59 asignaturas y restricción de franjas matutinas.</p>
            </div>
            <div className="p-3 bg-indigo-900/60 rounded-lg border border-indigo-700">
              <div className="text-indigo-300 font-semibold">Riesgo de Cruces en 1º y 2º Semestre</div>
              <div className="text-2xl font-bold text-amber-300 mt-1">Bajo (3.2%)</div>
              <p className="text-[10px] text-indigo-200 mt-1">Compatibilidad docente garantizada por alta disponibilidad de Ciencias Básicas.</p>
            </div>
            <div className="p-3 bg-indigo-900/60 rounded-lg border border-indigo-700">
              <div className="text-indigo-300 font-semibold">Demanda de Capacidad en Laboratorios</div>
              <div className="text-2xl font-bold text-emerald-300 mt-1">Estable (88%)</div>
              <p className="text-[10px] text-indigo-200 mt-1">LAB-COMP-01 y LAB-COMP-02 cubren requerimientos de Programación e Investigación de Operaciones.</p>
            </div>
          </div>
        </div>
      )}

      {/* Tarjeta Fija de Diagnóstico (K1 y K2) */}
      <div className="bg-amber-50/70 border border-amber-200 p-5 rounded-xl space-y-3">
        <div className="flex items-center space-x-2">
          <HelpCircle className="w-4 h-4 text-amber-700" />
          <h2 className="text-xs font-bold text-amber-900 uppercase tracking-wider">
            Antecedentes del Diagnóstico (Percepciones Estudiantiles Previas)
          </h2>
        </div>
        <p className="text-xs text-slate-600">
          Resultados de la encuesta exploratoria realizada a estudiantes de Ingeniería Civil Industrial de la ULS (n = 29, muestra voluntaria).
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-white p-4 rounded-lg border border-amber-200 shadow-2xs">
            <div className="text-xs font-semibold text-slate-500">K1 · Choques Horarios Percibidos</div>
            <div className="text-2xl font-black text-amber-800 mt-1">62.1 %</div>
            <div className="text-xs text-slate-600 mt-1">18 de 29 estudiantes encuestados</div>
            <div className="text-[11px] text-slate-500 mt-0.5">Nota: Mide experiencia percibida; no constituye tasa oficial de colisiones institucionales.</div>
          </div>

          <div className="bg-white p-4 rounded-lg border border-amber-200 shadow-2xs">
            <div className="text-xs font-semibold text-slate-500">K2 · Cambios Horarios Percibidos</div>
            <div className="text-2xl font-black text-amber-800 mt-1">55.2 %</div>
            <div className="text-xs text-slate-600 mt-1">16 de 29 estudiantes encuestados</div>
            <div className="text-[11px] text-slate-500 mt-0.5">Nota: Estudiantes que reportaron modificaciones sobre horarios informados.</div>
          </div>
        </div>
      </div>

      {/* KPI Operativos (K3 a K7) */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
        <div>
          <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
            Indicadores Operativos Calculados en Tiempo Real (K3 a K7)
          </h2>
          <p className="text-xs text-slate-500">
            Regla del sistema: Si el denominador es 0 o no hay datos suficientes, se exhibe 'No calculable' (nunca cero artificial).
          </p>
        </div>

        {cargando ? (
          <div className="text-center py-8 text-xs text-slate-400">Calculando indicadores...</div>
        ) : kpi ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {Object.entries(kpi.kpis_operativos).map(([key, item]) => (
              <div key={key} className="bg-slate-50 p-4 rounded-lg border border-slate-200 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between text-xs font-bold text-slate-600">
                    <span>{key}</span>
                    <span className="text-[10px] bg-slate-200 text-slate-800 px-2 py-0.5 rounded font-mono">
                      Num: {item.numerador} / Den: {item.denominador}
                    </span>
                  </div>
                  <h3 className="text-sm font-bold text-slate-800 mt-1">{item.nombre}</h3>
                </div>

                <div className="mt-4">
                  <div className="text-3xl font-black text-blue-900">
                    {item.valor !== 'No calculable' ? `${item.valor} ${item.unidad}` : 'No calculable'}
                  </div>
                  <p className="text-[11px] text-slate-500 mt-1.5 leading-snug">
                    {item.interpretacion}
                  </p>
                </div>
              </div>
            ))}
          </div>
        ) : null}
      </div>
    </div>
  );
};
