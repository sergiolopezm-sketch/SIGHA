import React, { useState } from 'react';
import { Search, Calendar, AlertTriangle, CheckCircle, Info } from 'lucide-react';
import { Ayuda, TEXTOS_AYUDA } from '../components/Ayuda';

export const SimulacionView: React.FC = () => {
  const [seleccionadas, setSeleccionadas] = useState<string[]>([
    'Cálculo Diferencial (23011)',
    'Álgebra (23012)'
  ]);

  return (
    <div className="space-y-4">
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
              Perfil Estudiante · RF12
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Consulta del horario vigente y chequeo de topes sin matrícula efectiva
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Simulador Estudiantil de Combinación de Horarios
          </h1>
        </div>
      </div>

      <Ayuda titulo="Ayuda para estudiantes" abiertaInicial>
        {TEXTOS_AYUDA.simulador}
        {TEXTOS_AYUDA.choque}
        {TEXTOS_AYUDA.rolEstudiante}
      </Ayuda>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm space-y-3">
          <h2 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
            1. Asignaturas Seleccionadas
          </h2>
          <div className="space-y-2">
            {seleccionadas.map((asig, i) => (
              <div key={i} className="flex items-center justify-between p-2 rounded bg-slate-50 border border-slate-200 text-xs">
                <span className="font-semibold text-slate-800">{asig}</span>
                <span className="text-[10px] bg-blue-100 text-blue-800 px-1.5 py-0.5 rounded">Sec 1</span>
              </div>
            ))}
          </div>

          <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg text-xs text-blue-900 flex items-start space-x-2">
            <Info className="w-4 h-4 text-blue-600 flex-shrink-0 mt-0.5" />
            <span>Esta simulación consulta la versión oficial publicada vigente. No reserva vacantes ni efectúa inscripción académica formal.</span>
          </div>
        </div>

        <div className="md:col-span-2 bg-white p-4 rounded-xl border border-slate-200 shadow-sm space-y-3">
          <h2 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
            2. Resultado de Compatibilidad de Horarios
          </h2>

          <div className="p-4 rounded-lg bg-emerald-50 border border-emerald-200 flex items-center space-x-3">
            <CheckCircle className="w-6 h-6 text-emerald-600 flex-shrink-0" />
            <div>
              <div className="text-xs font-bold text-emerald-900">Combinación Horaria Compatible (Cero Topes)</div>
              <div className="text-[11px] text-emerald-800 mt-0.5">
                Cálculo Diferencial (Lunes 08:00 - 09:30) y Álgebra v2 (Martes 08:00 - 09:30) no presentan superposiciones.
              </div>
            </div>
          </div>

          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 text-xs space-y-2 text-slate-700">
            <div className="font-semibold text-slate-900">Resumen Semanal Proyectado:</div>
            <div className="grid grid-cols-2 gap-2 text-[11px]">
              <div>• Lunes: 08:00 - 09:30 (Cálculo · CETEC-101)</div>
              <div>• Martes: 08:00 - 09:30 (Álgebra · CETEC-101)</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
