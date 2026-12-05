import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { Asignatura } from '../types';
import { BookOpen, PlusCircle, CheckCircle2, Clock, Send, Search } from 'lucide-react';
import { useRol, puede, SinPermiso } from '../permisos';

export const CatalogoView: React.FC = () => {
  const rol = useRol();
  const [asignaturas, setAsignaturas] = useState<Asignatura[]>([]);
  const [nivelSeleccionado, setNivelSeleccionado] = useState<number | undefined>(undefined);
  const [busqueda, setBusqueda] = useState<string>('');
  const [cargando, setCargando] = useState<boolean>(true);
  const [modalAbierto, setModalAbierto] = useState<boolean>(false);
  const [asigSeleccionada, setAsigSeleccionada] = useState<Asignatura | null>(null);

  const cargarAsignaturas = async () => {
    setCargando(true);
    try {
      const data = await api.getAsignaturas(nivelSeleccionado);
      setAsignaturas(data);
    } catch (e) {
      console.error(e);
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    cargarAsignaturas();
  }, [nivelSeleccionado]);

  const asignaturasFiltradas = asignaturas.filter(a =>
    a.nombre.toLowerCase().includes(busqueda.toLowerCase()) ||
    a.codigo.toLowerCase().includes(busqueda.toLowerCase())
  );

  const handleEmitirSolicitud = async (asig: Asignatura) => {
    try {
      await api.crearSolicitud({
        escuela_id: 1,
        prestador_id: asig.unidad_prestadora_id || 2,
        asignatura_plan_id: asig.id,
        periodo_id: 1,
        modalidad: "Presencial",
        horas_teoria: asig.horas_teoria,
        horas_lab: asig.horas_lab,
        secciones_estimadas: 1,
        cupo_estimado: 35,
        fecha_limite: "2026-01-20"
      });
      alert(`Solicitud de docencia para ${asig.nombre} emitida con éxito.`);
      await cargarAsignaturas();
    } catch (e: any) {
      alert(e.message || 'Error al emitir solicitud');
    }
  };

  return (
    <div className="space-y-4">
      {/* Encabezado del Módulo */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
              S1 Operación · RF01, RF02
            </span>
            <span className="text-xs text-slate-500 font-medium">
              59 asignaturas de la planilla del currículo antiguo ICI
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Catálogo de Asignaturas y Demanda Curricular
          </h1>
        </div>

        <div className="flex items-center gap-2 flex-wrap w-full md:w-auto">
          {/* Buscador */}
          <div className="relative flex-1 md:w-64">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
            <input
              type="text"
              placeholder="Buscar por código o nombre..."
              value={busqueda}
              onChange={(e) => setBusqueda(e.target.value)}
              className="w-full bg-slate-50 border border-slate-300 rounded-lg pl-8 pr-3 py-1.5 text-xs text-slate-800 focus:ring-1 focus:ring-blue-600 focus:outline-none"
            />
          </div>

          {/* Selector de Nivel */}
          <select
            value={nivelSeleccionado ?? ''}
            onChange={(e) => setNivelSeleccionado(e.target.value ? Number(e.target.value) : undefined)}
            className="bg-slate-50 border border-slate-300 rounded-lg px-3 py-1.5 text-xs text-slate-700 font-medium focus:ring-1 focus:ring-blue-600"
          >
            <option value="">Todos los Niveles (1º al 12º)</option>
            {Array.from({ length: 12 }, (_, i) => i + 1).map((n) => (
              <option key={n} value={n}>{n}º Semestre</option>
            ))}
          </select>
        </div>
      </div>

      {/* Tabla de Asignaturas */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 bg-slate-50 border-b border-slate-200 flex justify-between items-center text-xs text-slate-600 font-medium">
          <span>Mostrando {asignaturasFiltradas.length} asignaturas · Fuente: planilla "Asignaturas Ingeniería Civil Industrial ULS" (plan antiguo). *Prestador y obligatoriedad son simulados.</span>
          <span className="text-[11px] bg-slate-200 text-slate-700 px-2 py-0.5 rounded font-mono">
            Plan 12 Semestres
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-100 text-slate-700 text-[11px] font-bold uppercase tracking-wider border-b border-slate-200">
                <th className="py-2.5 px-3">Código</th>
                <th className="py-2.5 px-3">Asignatura</th>
                <th className="py-2.5 px-2 text-center">Nivel</th>
                <th className="py-2.5 px-3 text-center">T / L / CT</th>
                <th className="py-2.5 px-2 text-center">Periodicidad</th>
                <th className="py-2.5 px-3">Requisito(s)</th>
                <th className="py-2.5 px-3">Depto. Prestador*</th>
                <th className="py-2.5 px-3 text-center">Estado Demanda</th>
                <th className="py-2.5 px-3 text-center">Acciones S1</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {cargando ? (
                <tr>
                  <td colSpan={9} className="py-8 text-center text-slate-400">
                    Cargando catálogo curricular...
                  </td>
                </tr>
              ) : (
                asignaturasFiltradas.map((asig) => (
                  <tr key={asig.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-2.5 px-3 font-mono font-bold text-slate-800">
                      {asig.codigo}
                    </td>
                    <td className="py-2.5 px-3 font-semibold text-slate-900">
                      {asig.nombre}
                      {!asig.obligatoria && (
                        <span className="ml-2 text-[10px] bg-amber-100 text-amber-800 px-1.5 py-0.5 rounded font-normal">
                          Electivo
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 px-2 text-center font-bold text-slate-700">
                      {asig.nivel}º
                    </td>
                    <td className="py-2.5 px-3 text-center font-mono text-slate-600 whitespace-nowrap" title="Horas de teoría / laboratorio / créditos según la planilla">
                      {asig.horas_teoria} / {asig.horas_lab} / {asig.creditos}
                    </td>
                    <td className="py-2.5 px-2 text-center text-slate-700">
                      {asig.periodicidad}
                    </td>
                    <td className="py-2.5 px-3 text-slate-600 font-mono text-[11px]" title={asig.prerrequisitos.length ? `Relacionado con: ${asig.prerrequisitos.join(', ')}` : ''}>
                      {asig.requisito_original || '—'}
                    </td>
                    <td className="py-2.5 px-3 text-slate-500 font-medium" title="Asignación simulada: la planilla no indica el departamento prestador">
                      {asig.prestador_nombre}
                    </td>
                    <td className="py-2.5 px-3 text-center">
                      <span
                        className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase ${
                          asig.estado_solicitud === 'respondido'
                            ? 'bg-emerald-100 text-emerald-800'
                            : asig.estado_solicitud === 'enviado'
                            ? 'bg-blue-100 text-blue-800'
                            : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {asig.estado_solicitud}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-center">
                      {asig.estado_solicitud === 'Sin solicitud emitida' ? (
                        !puede(rol, 'emitir_solicitud') ? (
                          <SinPermiso accion="emitir_solicitud" compacto />
                        ) : (
                        <button
                          onClick={() => handleEmitirSolicitud(asig)}
                          className="flex items-center space-x-1 mx-auto bg-blue-600 hover:bg-blue-700 text-white text-[11px] font-bold px-2.5 py-1 rounded shadow-2xs transition"
                        >
                          <Send className="w-3 h-3" />
                          <span>Solicitar</span>
                        </button>
                        )
                      ) : (
                        <span className="text-[11px] text-slate-400 font-medium">Emitida</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
