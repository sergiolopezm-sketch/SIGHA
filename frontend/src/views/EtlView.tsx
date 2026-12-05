import React, { useState } from 'react';
import { UploadCloud, FileSpreadsheet, CheckCircle2, AlertTriangle, ArrowRight, X } from 'lucide-react';
import { useRol, puede, SinPermiso } from '../permisos';

export const EtlView: React.FC = () => {
  const rol = useRol();
  const [paso, setPaso] = useState<number>(1);
  const [entidad, setEntidad] = useState<string>('asignaturas');

  return (
    <div className="space-y-4">
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded">
              ETL Pipeline · Sección 11
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Carga transaccional con previsualización, validación y cancelación
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Asistente de Importación de Datos (CSV / Excel)
          </h1>
        </div>
      </div>

      {/* Pasos */}
      <div className="flex items-center justify-between bg-white p-3 rounded-xl border border-slate-200 text-xs font-semibold">
        {['1. Archivo y Entidad', '2. Mapeo de Columnas', '3. Calidad y Preview', '4. Reconciliación'].map((nom, i) => (
          <div key={i} className={`flex items-center space-x-2 ${paso === i + 1 ? 'text-blue-700' : 'text-slate-400'}`}>
            <span className={`w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-bold ${
              paso === i + 1 ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-500'
            }`}>
              {i + 1}
            </span>
            <span>{nom}</span>
          </div>
        ))}
      </div>

      {/* Contenido según paso */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
        {paso === 1 && (
          <div className="space-y-4">
            <div className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Seleccione la Entidad Destino
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {[
                { id: 'asignaturas', label: 'Asignaturas (Plan de Estudios)', desc: 'Código, nombre, horas y créditos.' },
                { id: 'docentes', label: 'Cuerpo Docente y Disponibilidad', desc: 'Alias, departamento y jornadas.' },
                { id: 'salas', label: 'Infraestructura y Aulas', desc: 'Salas, laboratorios, tipos y capacidades.' },
              ].map(item => (
                <div
                  key={item.id}
                  onClick={() => setEntidad(item.id)}
                  className={`p-4 rounded-xl border cursor-pointer transition ${
                    entidad === item.id
                      ? 'border-blue-600 bg-blue-50/50 text-blue-950 ring-1 ring-blue-600'
                      : 'border-slate-200 hover:border-slate-300 bg-white text-slate-700'
                  }`}
                >
                  <div className="text-xs font-bold">{item.label}</div>
                  <div className="text-[11px] text-slate-500 mt-1">{item.desc}</div>
                </div>
              ))}
            </div>

            {/* Zona de subida */}
            <div className="border-2 border-dashed border-slate-300 rounded-xl p-8 text-center space-y-3">
              <UploadCloud className="w-10 h-10 text-slate-400 mx-auto" />
              <div>
                <div className="text-xs font-bold text-slate-700">Arrastre su archivo CSV o Excel (.xlsx) aquí</div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Protección de privacidad: No cargue datos personales reales de académicos ni estudiantes.
                </div>
              </div>
              <button
                onClick={() => setPaso(2)}
                className="bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold px-4 py-2 rounded-lg shadow-sm transition"
              >
                Cargar Archivo de Ejemplo
              </button>
            </div>
          </div>
        )}

        {paso === 2 && (
          <div className="space-y-4 text-xs">
            <div className="font-bold text-slate-800 uppercase tracking-wider">
              Mapeo de Columnas (Planilla ICI → Entidad Asignatura)
            </div>
            <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 space-y-2">
              <div className="flex justify-between font-semibold text-slate-700">
                <span>Columna de Archivo</span>
                <span>Campo Destino Base de Datos</span>
              </div>
              <div className="flex justify-between items-center py-1 border-t border-slate-200">
                <span className="font-mono text-slate-600">COD_ASIG</span>
                <span className="font-bold text-blue-900">codigo (String)</span>
              </div>
              <div className="flex justify-between items-center py-1 border-t border-slate-200">
                <span className="font-mono text-slate-600">NOMBRE_ASIGNATURA</span>
                <span className="font-bold text-blue-900">nombre (String)</span>
              </div>
              <div className="flex justify-between items-center py-1 border-t border-slate-200">
                <span className="font-mono text-slate-600">SEMESTRE_NIVEL</span>
                <span className="font-bold text-blue-900">nivel (Integer)</span>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button onClick={() => setPaso(1)} className="px-3 py-1.5 border rounded text-slate-600">Atrás</button>
              <button onClick={() => setPaso(3)} className="px-4 py-1.5 bg-blue-600 text-white font-bold rounded">Continuar a Preview</button>
            </div>
          </div>
        )}

        {paso === 3 && (
          <div className="space-y-4 text-xs">
            <div className="flex items-center justify-between">
              <div className="font-bold text-slate-800 uppercase tracking-wider">Control de Calidad y Previsualización</div>
              <span className="text-emerald-700 font-bold">59 Registros Validados (0 Errores)</span>
            </div>

            <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg text-emerald-900 leading-snug">
              ✓ Estructura de tipos íntegra. Códigos únicos sin duplicados. Período asignado: 2026-1. Cancelar en este punto no altera ninguna tabla en la base de datos.
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button onClick={() => setPaso(1)} className="px-3 py-1.5 border rounded text-slate-600">Cancelar (Sin cambios)</button>
              {puede(rol, 'importar_datos') ? (
                <button onClick={() => { alert('Importación transaccional completada con éxito.'); setPaso(1); }} className="px-4 py-1.5 bg-emerald-600 text-white font-bold rounded">
                  Confirmar e Insertar Lote
                </button>
              ) : (
                <SinPermiso accion="importar_datos" />
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
