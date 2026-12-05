import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { Escuela, KpiData, Periodo } from '../types';
import { BarChart3, Filter, Download } from 'lucide-react';
import { BloqueDiagnostico, GrillaKpis } from '../components/KpiTablero';
import { Ayuda, TEXTOS_AYUDA } from '../components/Ayuda';

const SIGLA_S1 = ['S1a', 'S1b', 'S1c', 'S1d', 'S1e'];

export const KpiView: React.FC = () => {
  const [escuelas, setEscuelas] = useState<Escuela[]>([]);
  const [periodos, setPeriodos] = useState<Periodo[]>([]);
  const [escuelaId, setEscuelaId] = useState<string>('');
  const [periodoId, setPeriodoId] = useState<string>('');
  const [corte, setCorte] = useState<string>('');
  const [data, setData] = useState<KpiData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);

  useEffect(() => {
    api.getEscuelas().then(setEscuelas).catch(() => setEscuelas([]));
    api.getPeriodos().then(setPeriodos).catch(() => setPeriodos([]));
  }, []);

  useEffect(() => {
    setCargando(true);
    setError(null);
    api.getKpi({
      escuela_id: escuelaId ? Number(escuelaId) : undefined,
      periodo_id: periodoId ? Number(periodoId) : undefined,
      corte: corte || undefined,
    })
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setCargando(false));
  }, [escuelaId, periodoId, corte]);

  const exportarCsv = () => {
    if (!data) return;
    const filas = [
      ['id', 'nombre', 'numerador', 'denominador', 'valor', 'estado', 'meta', 'corte', 'version_formula', 'motivo_nc'],
      ...data.kpis.map((k) => [k.id, k.nombre, k.numerador, k.denominador, k.valor ?? 'N/C', k.estado, k.umbral, k.corte,
        k.version_formula, k.motivo_nc ?? '']),
    ];
    const csv = filas.map((f) => f.map((c) => `"${String(c ?? '').replace(/"/g, '""')}"`).join(';')).join('\n');
    const url = URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = `sigha_kpi_${escuelaId || 'todas'}_${periodoId || 'todos'}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4">
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm space-y-3">
        <div className="flex items-center justify-between gap-2">
          <div>
            <span className="text-[10px] font-bold bg-indigo-100 text-indigo-800 px-2 py-0.5 rounded">S4 Inteligencia · RF11</span>
            <h1 className="text-xl font-bold text-slate-900 mt-1 flex items-center gap-2">
              <BarChart3 className="w-5 h-5 text-indigo-700" /> Tablero de gestión de horarios
            </h1>
          </div>
          <button onClick={exportarCsv} disabled={!data}
            className="flex items-center gap-1.5 text-xs font-semibold border border-slate-300 px-3 py-1.5 rounded-lg hover:bg-slate-50">
            <Download className="w-4 h-4" /> Exportar CSV
          </button>
        </div>

        <div className="flex flex-wrap items-end gap-3 text-xs" role="group" aria-label="Filtros del tablero">
          <Filter className="w-4 h-4 text-slate-500 mb-2" />
          <label className="flex flex-col gap-1 font-semibold text-slate-700">
            Escuela (S1)
            <select value={escuelaId} onChange={(e) => setEscuelaId(e.target.value)}
              className="border border-slate-300 rounded px-2 py-1.5 font-normal">
              <option value="">Todas las escuelas</option>
              {escuelas.map((e, i) => (
                <option key={e.id} value={e.id}>{SIGLA_S1[i] ?? 'S1'} · {e.nombre.replace('Escuela de ', '')}</option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1 font-semibold text-slate-700">
            Período
            <select value={periodoId} onChange={(e) => setPeriodoId(e.target.value)}
              className="border border-slate-300 rounded px-2 py-1.5 font-normal">
              <option value="">Todos los períodos</option>
              {periodos.map((p) => <option key={p.id} value={p.id}>{p.etiqueta}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1 font-semibold text-slate-700">
            Fecha de corte
            <input type="date" value={corte} onChange={(e) => setCorte(e.target.value)}
              className="border border-slate-300 rounded px-2 py-1 font-normal" />
          </label>
          {corte && <button onClick={() => setCorte('')} className="text-blue-700 underline mb-1.5">Usar fecha de hoy</button>}
        </div>
      </div>

      <Ayuda titulo="¿Cómo leer este tablero?">{TEXTOS_AYUDA.nc}</Ayuda>

      {error && <div className="bg-red-50 border border-red-200 text-red-800 text-xs p-3 rounded-lg">{error}</div>}
      {cargando && <div className="text-xs text-slate-400 p-4">Calculando indicadores…</div>}

      {data && !cargando && (
        <>
          <BloqueDiagnostico data={data} />

          <div className="bg-slate-50 border border-slate-200 p-5 rounded-xl space-y-3">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-1">
              <h2 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                Indicadores operativos K3–K7 (datos sintéticos de la demostración)
              </h2>
              <span className="text-[11px] text-slate-500">Corte: {data.filtros.corte}</span>
            </div>
            <GrillaKpis data={data} />
            <p className="text-[11px] text-slate-500">{data.aviso}</p>
          </div>

          <div className="bg-white border border-slate-200 p-4 rounded-xl">
            <h3 className="text-xs font-bold text-slate-800 uppercase mb-2">Indicadores complementarios (futuros)</h3>
            <ul className="text-xs text-slate-600 space-y-1">
              {data.complementarios.map((c) => (
                <li key={c.id}><strong>{c.id} · {c.nombre}:</strong> N/C. {c.motivo_nc}</li>
              ))}
            </ul>
          </div>
        </>
      )}
    </div>
  );
};
