import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { VersionHorario, ProgramacionEstado } from '../types';
import { FileCheck, CheckCircle2, AlertCircle, GitCompare, ArrowRight, Shield, CalendarCheck } from 'lucide-react';
import { useRol, puede, SinPermiso, ETIQUETA_ROL, Accion } from '../permisos';

export const VersionesView: React.FC = () => {
  const [versiones, setVersiones] = useState<VersionHorario[]>([]);
  const [programacion, setProgramacion] = useState<ProgramacionEstado | null>(null);
  const [cargando, setCargando] = useState<boolean>(true);
  const [errorTransicion, setErrorTransicion] = useState<string | null>(null);
  const [mensaje, setMensaje] = useState<string | null>(null);
  const [diffAbierto, setDiffAbierto] = useState<boolean>(false);
  const rol = useRol();

  const cargarVersiones = async () => {
    setCargando(true);
    try {
      const [data, prog] = await Promise.all([api.getVersiones(), api.getProgramacion()]);
      setVersiones(data);
      setProgramacion(prog);
    } catch (e) {
      console.error(e);
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    cargarVersiones();
  }, []);

  const handleTransicion = async (propId: number, nuevoEstado: string) => {
    setErrorTransicion(null);
    setMensaje(null);
    try {
      await api.avanzarVersion(propId, nuevoEstado, ETIQUETA_ROL[rol], "Validación y avance de ciclo de vida");
      await cargarVersiones();
    } catch (e: any) {
      setErrorTransicion(e.message || "Error al avanzar estado de versión");
    }
  };

  const handlePublicarPeriodo = async () => {
    setErrorTransicion(null);
    setMensaje(null);
    try {
      const res = await api.publicarProgramacion(ETIQUETA_ROL[rol]);
      setMensaje(`Programación ${res.programacion.periodo} v${res.programacion.numero_version} publicada: es la única vigente del período.`);
      await cargarVersiones();
    } catch (e: any) {
      setErrorTransicion(e.message || "No se pudo publicar la programación del período");
    }
  };

  // Solo la versión más reciente de cada sección puede avanzar; las anteriores son historial
  const esUltimaVersion = (v: VersionHorario) =>
    !versiones.some((o) => o.asignatura_codigo === v.asignatura_codigo && o.seccion_numero === v.seccion_numero && o.numero_version > v.numero_version);

  const BotonTransicion: React.FC<{ v: VersionHorario; destino: string; accion: Accion; etiqueta: string; color: string }> = ({ v, destino, accion, etiqueta, color }) =>
    puede(rol, accion) ? (
      <button
        onClick={() => handleTransicion(v.propuesta_id, destino)}
        className={`${color} text-white px-2 py-0.5 rounded text-[10px] font-bold`}
      >
        {etiqueta}
      </button>
    ) : (
      <SinPermiso accion={accion} compacto />
    );

  return (
    <div className="space-y-4">
      {/* Encabezado */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-purple-100 text-purple-800 px-2 py-0.5 rounded">
              S3 Control · RF08, RF09, RF10
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Sección: Borrador → En revisión → Validado → Aprobado · Período: una sola programación publicada vigente
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Control de Versiones y Diff Visual de Horarios
          </h1>
        </div>

        <button
          onClick={() => setDiffAbierto(!diffAbierto)}
          className="flex items-center space-x-1.5 bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold px-3.5 py-2 rounded-lg shadow-sm transition"
        >
          <GitCompare className="w-4 h-4" />
          <span>{diffAbierto ? 'Ocultar Comparador Diff' : 'Ver Comparador Diff (v1 vs v2)'}</span>
        </button>
      </div>

      {errorTransicion && (
        <div className="bg-red-50 border border-red-200 text-red-900 text-xs p-3 rounded-lg flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
          <span>{errorTransicion}</span>
        </div>
      )}
      {mensaje && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs p-3 rounded-lg flex items-center space-x-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
          <span>{mensaje}</span>
        </div>
      )}

      {/* Programación vigente del período (una sola por período) */}
      {programacion && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 flex flex-col lg:flex-row gap-4 justify-between">
          <div className="space-y-1 text-xs">
            <div className="flex items-center gap-2">
              <CalendarCheck className="w-4 h-4 text-emerald-700" />
              <span className="font-bold text-slate-900 text-sm">Programación oficial del período {programacion.periodo}</span>
            </div>
            {programacion.vigente ? (
              <div className="text-slate-700">
                <span className="bg-emerald-600 text-white font-bold px-2 py-0.5 rounded text-[10px] mr-2">
                  Vigente v{programacion.vigente.numero_version}
                </span>
                {programacion.vigente.total_secciones} secciones · publicada {programacion.vigente.fecha_publicacion} por {programacion.vigente.publicada_por}
              </div>
            ) : (
              <div className="text-amber-800 font-semibold">Sin programación publicada en este período.</div>
            )}
            <div className="text-slate-500">
              Secciones aprobadas: {programacion.secciones_aprobadas}/{programacion.secciones_totales} · Bloqueantes abiertos: {programacion.bloqueantes_abiertos}
              {programacion.secciones_pendientes.length > 0 && (
                <> · Pendientes: {programacion.secciones_pendientes.join(', ')}</>
              )}
            </div>
          </div>
          <div className="flex items-center">
            {puede(rol, 'publicar_programacion') ? (
              <button
                onClick={handlePublicarPeriodo}
                disabled={!programacion.puede_publicar}
                title={programacion.puede_publicar ? '' : 'Requiere todas las secciones aprobadas y cero bloqueantes'}
                className="bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-300 disabled:cursor-not-allowed text-white text-xs font-bold px-4 py-2 rounded-lg shadow-sm"
              >
                Publicar programación del período
              </button>
            ) : (
              <SinPermiso accion="publicar_programacion" />
            )}
          </div>
        </div>
      )}

      {/* Comparador Visual Diff */}
      {diffAbierto && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <GitCompare className="w-4 h-4 text-blue-600" />
              Comparador Lado a Lado: Versión v1 (Borrador con conflicto) vs Versión v2 (Conciliada y aprobada)
            </h2>
            <span className="text-xs text-slate-400">Asignatura: Álgebra (23012) · Sección 1</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Lado Izquierdo: v1 */}
            <div className="p-4 rounded-lg bg-red-50/50 border border-red-200 text-xs space-y-2">
              <div className="flex justify-between items-center font-bold text-red-900">
                <span>Versión v1 (Original Inicial)</span>
                <span className="bg-red-200 text-red-900 px-2 py-0.5 rounded text-[10px]">Borrador Histórico</span>
              </div>
              <div className="space-y-1 text-slate-700">
                <div><strong>Día y Horario:</strong> Lunes 08:00 - 09:30 (Bloques 01-02)</div>
                <div><strong>Aula:</strong> CETEC-101 (Capacidad 45)</div>
                <div><strong>Docente:</strong> Docente 02 (Álgebra)</div>
                <div className="text-red-700 font-semibold pt-1">
                  ⚠️ Conflicto detectado: Colisión H02 con Cálculo Diferencial en la misma sala.
                </div>
              </div>
            </div>

            {/* Lado Derecho: v2 */}
            <div className="p-4 rounded-lg bg-emerald-50/50 border border-emerald-200 text-xs space-y-2">
              <div className="flex justify-between items-center font-bold text-emerald-900">
                <span>Versión v2 (Propuesta Conciliada)</span>
                <span className="bg-emerald-200 text-emerald-900 px-2 py-0.5 rounded text-[10px]">Aprobada S3</span>
              </div>
              <div className="space-y-1 text-slate-700">
                <div><strong>Día y Horario:</strong> <span className="bg-emerald-100 px-1 font-bold">Martes 08:00 - 09:30</span> (Bloques 01-02)</div>
                <div><strong>Aula:</strong> CETEC-101 (Capacidad 45)</div>
                <div><strong>Docente:</strong> Docente 02 (Álgebra)</div>
                <div className="text-emerald-700 font-semibold pt-1">
                  ✓ Validación superada: sin colisión H02. Aprobada por S3; entra en vigencia al publicarse la programación del período.
                </div>
              </div>
            </div>
          </div>

          <div className="p-3 bg-slate-50 rounded border border-slate-200 text-[11px] text-slate-600 flex items-center justify-between">
            <span><strong>Motivo del cambio:</strong> Conciliación S2 por superposición de uso de sala H02. Aprobado formalmente bajo expediente S3-2026-001.</span>
            <span className="text-slate-400 font-mono">Trazabilidad inmutable</span>
          </div>
        </div>
      )}

      {/* Listado de Propuestas y Versiones */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-slate-100 flex justify-between items-center text-xs">
          <span className="font-bold text-slate-800">Versiones Registradas por Sección Curricular</span>
          <span className="text-slate-500">La vigencia la otorga la programación publicada del período, no cada sección</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-50 text-slate-700 text-[11px] font-bold uppercase tracking-wider border-b border-slate-200">
                <th className="py-2.5 px-3">Asignatura</th>
                <th className="py-2.5 px-2 text-center">Sección</th>
                <th className="py-2.5 px-2 text-center">Versión</th>
                <th className="py-2.5 px-3 text-center">Estado de Ciclo</th>
                <th className="py-2.5 px-3 text-center">Vigencia Oficial</th>
                <th className="py-2.5 px-3">Fecha Registro</th>
                <th className="py-2.5 px-3 text-center">Transición de Estado (S3)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {cargando ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">Cargando versiones...</td>
                </tr>
              ) : (
                versiones.map((v) => (
                  <tr key={v.propuesta_id} className="hover:bg-slate-50/80 transition">
                    <td className="py-2.5 px-3 font-semibold text-slate-900">
                      {v.asignatura_nombre} ({v.asignatura_codigo})
                    </td>
                    <td className="py-2.5 px-2 text-center font-bold text-slate-700">
                      Sec {v.seccion_numero}
                    </td>
                    <td className="py-2.5 px-2 text-center font-mono font-bold text-blue-900">
                      v{v.numero_version}
                    </td>
                    <td className="py-2.5 px-3 text-center">
                      <span
                        className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase ${
                          v.estado === 'publicado'
                            ? 'bg-emerald-100 text-emerald-800'
                            : v.estado === 'aprobado'
                            ? 'bg-blue-100 text-blue-800'
                            : v.estado === 'validado'
                            ? 'bg-indigo-100 text-indigo-800'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {v.estado}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-center">
                      {v.es_vigente ? (
                        <span className="text-[10px] font-bold bg-emerald-600 text-white px-2 py-0.5 rounded">
                          En programación vigente {v.periodo}
                        </span>
                      ) : (
                        <span className="text-[10px] text-slate-400 font-medium">No vigente</span>
                      )}
                    </td>
                    <td className="py-2.5 px-3 text-slate-500 font-mono text-[11px]">
                      {v.fecha_creacion}
                    </td>
                    <td className="py-2.5 px-3 text-center">
                      <div className="flex items-center justify-center gap-1">
                        {!esUltimaVersion(v) ? (
                          <span className="text-slate-400 text-[11px]">Historial (reemplazada)</span>
                        ) : (
                          <>
                            {v.estado === 'borrador' && (
                              <BotonTransicion v={v} destino="en_revision" accion="enviar_revision_validar" etiqueta="Enviar a Revisión" color="bg-blue-600 hover:bg-blue-700" />
                            )}
                            {v.estado === 'en_revision' && (
                              <BotonTransicion v={v} destino="validado" accion="enviar_revision_validar" etiqueta="Validar Reglas" color="bg-indigo-600 hover:bg-indigo-700" />
                            )}
                            {v.estado === 'validado' && (
                              <BotonTransicion v={v} destino="aprobado" accion="aprobar_version" etiqueta="Aprobar S3" color="bg-purple-600 hover:bg-purple-700" />
                            )}
                            {v.estado === 'aprobado' && (
                              <span className="text-blue-700 font-semibold text-[11px]">Lista para publicar con el período</span>
                            )}
                            {v.estado === 'publicado' && (
                              <span className="text-emerald-700 font-semibold text-[11px]">Publicada</span>
                            )}
                          </>
                        )}
                      </div>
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
