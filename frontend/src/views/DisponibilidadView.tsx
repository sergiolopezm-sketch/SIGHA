import React, { useState } from 'react';
import { Clock, CheckCircle2, User, MapPin } from 'lucide-react';

const BLOQUES_ULS = [
  '[01] 08:00 - 08:45', '[02] 08:45 - 09:30',
  '[03] 09:45 - 10:30', '[04] 10:30 - 11:15',
  '[05] 11:30 - 12:15', '[06] 12:15 - 13:00',
  '[07] 14:30 - 15:15', '[08] 15:15 - 16:00',
  '[09] 16:15 - 17:00', '[10] 17:00 - 17:45',
  '[11] 18:00 - 18:45', '[12] 18:45 - 19:30',
];

const DIAS = ['LUNES', 'MARTES', 'MIERCOLES', 'JUEVES', 'VIERNES', 'SABADO'];

export const DisponibilidadView: React.FC = () => {
  const [tipoRecurso, setTipoRecurso] = useState<'docente' | 'sala'>('docente');
  const [seleccionado, setSeleccionado] = useState<string>('Docente 01 (Matemáticas)');

  return (
    <div className="space-y-4">
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
              S2 Coordinación · RF03
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Estados: Propuesta (Prestador) vs Confirmada (Validada con fecha y responsable)
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Gestión de Restricciones y Disponibilidad de Recursos
          </h1>
        </div>

        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-lg border border-slate-200 p-0.5 bg-slate-50 text-xs font-semibold">
            <button
              onClick={() => { setTipoRecurso('docente'); setSeleccionado('Docente 01 (Matemáticas)'); }}
              className={`px-3 py-1.5 rounded-md flex items-center space-x-1.5 transition ${
                tipoRecurso === 'docente' ? 'bg-blue-600 text-white shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <User className="w-3.5 h-3.5" />
              <span>Docentes</span>
            </button>
            <button
              onClick={() => { setTipoRecurso('sala'); setSeleccionado('CETEC-101 (Capacidad 45)'); }}
              className={`px-3 py-1.5 rounded-md flex items-center space-x-1.5 transition ${
                tipoRecurso === 'sala' ? 'bg-blue-600 text-white shadow-xs' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <MapPin className="w-3.5 h-3.5" />
              <span>Salas y Aulas</span>
            </button>
          </div>
        </div>
      </div>

      {/* Selector de Recurso */}
      <div className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between text-xs">
        <div className="flex items-center space-x-3">
          <span className="font-bold text-slate-700">Recurso Seleccionado:</span>
          <select
            value={seleccionado}
            onChange={(e) => setSeleccionado(e.target.value)}
            className="bg-slate-50 border border-slate-300 rounded px-3 py-1 text-slate-800 font-semibold"
          >
            {tipoRecurso === 'docente' ? (
              <>
                <option value="Docente 01 (Matemáticas)">Docente 01 (Matemáticas - Completa 40h)</option>
                <option value="Docente 02 (Álgebra)">Docente 02 (Álgebra - Completa 40h)</option>
                <option value="Docente 03 (Física)">Docente 03 (Física - Completa 40h)</option>
                <option value="Docente 07 (Gestión)">Docente 07 (Gestión - Completa 40h)</option>
              </>
            ) : (
              <>
                <option value="CETEC-101 (Capacidad 45)">CETEC-101 (Aula Teórica · Cap: 45)</option>
                <option value="CETEC-201 (Capacidad 30)">CETEC-201 (Aula Teórica · Cap: 30)</option>
                <option value="AULA-MAGNA (Capacidad 90)">AULA-MAGNA (Aula Magna · Cap: 90)</option>
                <option value="LAB-COMP-01 (Capacidad 30)">LAB-COMP-01 (Laboratorio Computación · Cap: 30)</option>
              </>
            )}
          </select>
        </div>

        <div className="flex items-center space-x-3 text-[11px]">
          <span className="flex items-center space-x-1 text-emerald-700">
            <span className="w-3 h-3 bg-emerald-500 rounded-sm" />
            <span>Confirmada (Validada)</span>
          </span>
          <span className="flex items-center space-x-1 text-amber-700">
            <span className="w-3 h-3 bg-amber-400 rounded-sm" />
            <span>Propuesta (Pendiente)</span>
          </span>
          <span className="flex items-center space-x-1 text-slate-400">
            <span className="w-3 h-3 bg-slate-200 rounded-sm" />
            <span>No Disponible</span>
          </span>
        </div>
      </div>

      {/* Matriz Semanal de Disponibilidad */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-x-auto">
        <table className="w-full text-center text-xs border-collapse">
          <thead>
            <tr className="bg-gradient-to-r from-[#002447] to-[#003366] text-white text-[11px] uppercase tracking-wider">
              <th className="p-2.5 w-44 font-bold border-r border-blue-900">Bloque Horario ULS</th>
              {DIAS.map(d => (
                <th key={d} className="p-2.5 font-bold border-r border-blue-900 last:border-r-0">{d}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {BLOQUES_ULS.map((bloque, bIdx) => (
              <tr key={bIdx} className="hover:bg-slate-50">
                <td className="p-2 bg-slate-50 font-mono text-[11px] font-semibold text-slate-700 border-r border-slate-200 text-left pl-3">
                  {bloque}
                </td>
                {DIAS.map((dia, dIdx) => {
                  const esDisponible = bIdx < 8 && dia !== 'SABADO';
                  return (
                    <td key={dia} className="p-1 border-r border-slate-100 last:border-r-0">
                      {esDisponible ? (
                        <div className="py-1 px-2 rounded bg-emerald-50 border border-emerald-200 text-emerald-800 text-[10px] font-semibold flex items-center justify-center space-x-1">
                          <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                          <span>Confirmada</span>
                        </div>
                      ) : (
                        <div className="py-1 px-2 rounded bg-slate-100 text-slate-400 text-[10px]">
                          Bloqueado
                        </div>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
