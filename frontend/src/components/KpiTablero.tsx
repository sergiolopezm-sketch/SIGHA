import React, { useState } from 'react';
import { Kpi, KpiData } from '../types';
import { CheckCircle2, XCircle, MinusCircle, AlertTriangle, ChevronDown, ChevronUp } from 'lucide-react';

const SEMAFORO: Record<Kpi['estado'], { borde: string; chip: string; texto: string; icono: React.ReactNode }> = {
  cumple: { borde: 'border-emerald-300', chip: 'bg-emerald-100 text-emerald-800', texto: 'Cumple',
            icono: <CheckCircle2 className="w-3.5 h-3.5" /> },
  incumple: { borde: 'border-red-300', chip: 'bg-red-100 text-red-800', texto: 'No cumple',
              icono: <XCircle className="w-3.5 h-3.5" /> },
  revisar: { borde: 'border-amber-300', chip: 'bg-amber-100 text-amber-800', texto: 'Revisar cambios',
             icono: <AlertTriangle className="w-3.5 h-3.5" /> },
  nc: { borde: 'border-slate-300', chip: 'bg-slate-200 text-slate-700', texto: 'N/C',
        icono: <MinusCircle className="w-3.5 h-3.5" /> },
};

const formato = (v: number | null) => (v === null ? 'N/C' : `${v.toLocaleString('es-CL', { maximumFractionDigits: 2 })} %`);

const TarjetaKpi: React.FC<{ k: Kpi; compacta?: boolean }> = ({ k, compacta }) => {
  const [verDetalle, setVerDetalle] = useState(false);
  const s = SEMAFORO[k.estado];
  return (
    <div className={`bg-white p-4 rounded-lg border-2 ${s.borde} flex flex-col gap-2`}>
      <div className="flex items-center justify-between">
        <span className="font-mono font-bold text-slate-800 text-xs">{k.id}</span>
        <span className={`text-[10px] font-bold px-2 py-0.5 rounded flex items-center gap-1 ${s.chip}`}>
          {s.icono}{s.texto}
        </span>
      </div>
      <div className="text-xs font-semibold text-slate-800 leading-snug">{k.nombre}</div>
      <div className="text-2xl font-black text-blue-950">{formato(k.valor)}</div>
      <div className="text-[11px] text-slate-600">
        {k.numerador ?? 0} / {k.denominador ?? 0} · Meta piloto: <strong>{k.umbral}</strong>
      </div>
      {k.motivo_nc && <div className="text-[11px] text-slate-500 italic">{k.motivo_nc}</div>}
      {!compacta && (
        <>
          <div className="text-[10px] text-slate-500 leading-snug"><strong>Fórmula v{k.version_formula}:</strong> {k.formula}</div>
          <div className="text-[10px] text-slate-500">Frecuencia: {k.frecuencia} · {k.actuacion}</div>
          <div className="text-[10px] text-slate-400">Corte {k.corte} · Datos {k.clase_dato}</div>
          {k.detalle.length > 0 && (
            <button onClick={() => setVerDetalle(!verDetalle)} className="text-[10px] text-blue-700 font-semibold flex items-center gap-1 self-start">
              {verDetalle ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
              Detalle de registros ({k.detalle.length})
            </button>
          )}
          {verDetalle && (
            <ul className="text-[10px] text-slate-600 list-disc pl-4 space-y-0.5">
              {k.detalle.map((d, i) => <li key={i}>{d}</li>)}
            </ul>
          )}
        </>
      )}
    </div>
  );
};

export const BloqueDiagnostico: React.FC<{ data: KpiData }> = ({ data }) => (
  <div className="bg-amber-50/70 border border-amber-200 p-5 rounded-xl">
    <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 mb-3">
      <h2 className="text-xs font-bold text-amber-900 uppercase tracking-wider">
        Diagnóstico: encuesta estudiantil real (n = 29)
      </h2>
      <span className="text-[11px] text-amber-800 bg-amber-100 border border-amber-300 px-2 py-0.5 rounded font-medium">
        No se filtra por período ni se mezcla con los indicadores operativos
      </span>
    </div>
    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
      {data.diagnostico.indicadores.map((i) => (
        <div key={i.id} className="bg-white p-4 rounded-lg border border-amber-200">
          <div className="text-xs text-slate-500 font-medium">{i.id} · {i.nombre}</div>
          <div className="text-2xl font-black text-amber-700 mt-1">
            {i.valor.toLocaleString('es-CL', { maximumFractionDigits: 1 })} %{' '}
            <span className="text-xs font-semibold text-slate-500">({i.numerador} de {i.denominador})</span>
          </div>
        </div>
      ))}
    </div>
    <p className="text-[11px] text-amber-900 mt-2">{data.diagnostico.fuente}. {data.diagnostico.nota}</p>
  </div>
);

export const GrillaKpis: React.FC<{ data: KpiData; compacta?: boolean }> = ({ data, compacta }) => (
  <div className={`grid grid-cols-1 sm:grid-cols-2 ${compacta ? 'lg:grid-cols-5' : 'lg:grid-cols-3'} gap-3`}>
    {data.kpis.map((k) => <TarjetaKpi key={k.id} k={k} compacta={compacta} />)}
  </div>
);
