import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { SolicitudDocente } from '../types';


export const SolicitudesView: React.FC = () => {
  const [solicitudes, setSolicitudes] = useState<SolicitudDocente[]>([]);
  const [cargando, setCargando] = useState<boolean>(true);

  const cargarSolicitudes = async () => {
    setCargando(true);
    try {
      const data = await api.getSolicitudes();
      setSolicitudes(data);
    } catch (e) {
      console.error(e);
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    cargarSolicitudes();
  }, []);

  return (
    <div className="space-y-4">
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
              S1 Operación · RF02
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Circuito formal Escuela → Departamento Prestador
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Bandeja de Solicitudes y Requerimientos Docentes
          </h1>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-3 bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-700 flex justify-between items-center">
          <span>Requerimientos Emitidos ({solicitudes.length})</span>
          <span className="text-slate-400 font-normal">Período 2026-1</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-100 text-slate-700 text-[11px] font-bold uppercase tracking-wider border-b border-slate-200">
                <th className="py-2.5 px-3">Asignatura</th>
                <th className="py-2.5 px-2 text-center">Nivel</th>
                <th className="py-2.5 px-3">Depto. Destino</th>
                <th className="py-2.5 px-2 text-center">Horas T/L</th>
                <th className="py-2.5 px-2 text-center">Cupo</th>
                <th className="py-2.5 px-3 text-center">Fecha Límite</th>
                <th className="py-2.5 px-3 text-center">Estado Requerimiento</th>
                <th className="py-2.5 px-3">Respuesta Prestador</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {cargando ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-slate-400">Cargando requerimientos...</td>
                </tr>
              ) : solicitudes.map((sol) => (
                <tr key={sol.id} className="hover:bg-slate-50/80 transition">
                  <td className="py-2.5 px-3 font-semibold text-slate-900">
                    {sol.asignatura_nombre} ({sol.asignatura_codigo})
                  </td>
                  <td className="py-2.5 px-2 text-center font-bold text-slate-700">{sol.nivel}º</td>
                  <td className="py-2.5 px-3 text-slate-600 font-medium">{sol.prestador_nombre}</td>
                  <td className="py-2.5 px-2 text-center font-mono text-slate-600">{sol.horas_teoria}h / {sol.horas_lab}h</td>
                  <td className="py-2.5 px-2 text-center font-semibold text-slate-700">{sol.cupo_estimado}</td>
                  <td className="py-2.5 px-3 text-center font-mono text-slate-500">{sol.fecha_limite}</td>
                  <td className="py-2.5 px-3 text-center">
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase ${
                      sol.estado === 'respondido' ? 'bg-emerald-100 text-emerald-800' : 'bg-blue-100 text-blue-800'
                    }`}>
                      {sol.estado}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-slate-700">
                    <div className="font-semibold text-[11px] flex items-center gap-1">
                      <span className={`w-2 h-2 rounded-full ${
                        sol.factibilidad === 'confirmado' ? 'bg-emerald-500' : 'bg-amber-500'
                      }`} />
                      <span className="capitalize">{sol.factibilidad}</span>
                    </div>
                    <div className="text-[10px] text-slate-500">Docente sugerido: {sol.docente_sugerido}</div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
