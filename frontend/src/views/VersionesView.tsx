import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { VersionHorario, ProgramacionEstado, ComparacionVersion } from '../types';
import { Ayuda } from '../components/Ayuda';
import { FileCheck, CheckCircle2, AlertCircle, GitCompare, ArrowRight, Shield, CalendarCheck } from 'lucide-react';
import { useRol, puede, SinPermiso, ETIQUETA_ROL, Accion } from '../permisos';

export const VersionesView: React.FC = () => {
  const [versiones, setVersiones] = useState<VersionHorario[]>([]);
  const [programacion, setProgramacion] = useState<ProgramacionEstado | null>(null);
  const [cargando, setCargando] = useState<boolean>(true);
  const [errorTransicion, setErrorTransicion] = useState<string | null>(null);
  const [mensaje, setMensaje] = useState<string | null>(null);
  const [diffAbierto, setDiffAbierto] = useState<boolean>(window.location.hash === '#comparar');
  const [diffId, setDiffId] = useState<number | null>(null);
  const [diff, setDiff] = useState<ComparacionVersion | null>(null);
  const [errorDiff, setErrorDiff] = useState<string | null>(null);
  const rol = useRol();

  // Versiones que tienen una anterior con la cual compararse
  const comparables = versiones.filter((v) => v.numero_version > 1);

  useEffect(() => {
    if (!diffAbierto) return;
    const id = diffId ?? (comparables.length ? comparables[comparables.length - 1].propuesta_id : null);
    if (id === null) {
      setDiff(null);
      setErrorDiff('Aún no hay secciones con más de una versión. Concilie un conflicto para generar la versión 2.');
      return;
    }
    setDiffId(id);
    setErrorDiff(null);
    api.compararVersion(id).then(setDiff).catch((e) => setErrorDiff(e.message));
  }, [diffAbierto, diffId, versiones.length]);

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
    let fundamento = 'Validación y avance de ciclo de vida';
    if (nuevoEstado === 'aprobado') {
      const texto = window.prompt('Fundamento de la aprobación (queda registrado con su rol y la fecha):', '');
      if (texto === null) return;
      fundamento = texto;
    }
    try {
      await api.avanzarVersion(propId, nuevoEstado, ETIQUETA_ROL[rol], fundamento);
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
          <span>{diffAbierto ? 'Ocultar comparador' : 'Comparar versiones'}</span>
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
              Secciones aprobadas o publicadas: {programacion.secciones_aprobadas}/{programacion.secciones_totales} · Versiones nuevas por publicar: {programacion.versiones_nuevas_aprobadas} · Bloqueantes abiertos: {programacion.bloqueantes_abiertos}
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

      <Ayuda titulo="¿Cómo funciona la publicación?">
        <p>Cada sección avanza Borrador → En revisión → Validado → Aprobado. La aprobación exige un fundamento y no se permite con bloqueos abiertos.</p>
        <p>La autoridad S3 publica la <strong>programación completa del período</strong>; la anterior queda como historial. Si se cambia un horario ya publicado, se crea una versión nueva (la anterior no se modifica), se repite la aprobación y, al publicar, se genera un aviso para los estudiantes.</p>
      </Ayuda>

      {/* Comparador de versiones (datos reales) */}
      {diffAbierto && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 border-b border-slate-100 pb-3">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <GitCompare className="w-4 h-4 text-blue-600" /> Comparación de versiones por sección
            </h2>
            {comparables.length > 0 && (
              <select value={diffId ?? ''} onChange={(e) => setDiffId(Number(e.target.value))}
                className="border border-slate-300 rounded px-2 py-1 text-xs" aria-label="Versión a comparar">
                {comparables.map((v) => (
                  <option key={v.propuesta_id} value={v.propuesta_id}>
                    {v.asignatura_nombre} ({v.asignatura_codigo}) · v{v.numero_version - 1} → v{v.numero_version}
                  </option>
                ))}
              </select>
            )}
          </div>
          {errorDiff && <div className="text-xs text-slate-500">{errorDiff}</div>}
          {diff && (
            <>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                {[['antes', diff.version_anterior, 'bg-red-50/50 border-red-200'], ['despues', diff.version_nueva, 'bg-emerald-50/50 border-emerald-200']].map(([lado, ver, clase]: any) => (
                  <div key={lado} className={`p-4 rounded-lg border space-y-2 ${clase}`}>
                    <div className="font-bold text-slate-900 flex justify-between">
                      <span>Versión v{ver.numero}</span>
                      <span className="text-[10px] uppercase bg-white/70 px-2 py-0.5 rounded">{ver.estado}</span>
                    </div>
                    {(diff as any)[lado].map((ses: any, i: number) => (
                      <div key={i} className="text-slate-700 space-y-0.5">
                        <div><strong>{ses.tipo}:</strong> {ses.dia} {ses.horario} (bloques {ses.bloques})</div>
                        <div>Sala {ses.sala} · {ses.docente} · {ses.cupo} cupos</div>
                      </div>
                    ))}
                  </div>
                ))}
              </div>
              <div className="text-xs space-y-1 bg-slate-50 border border-slate-200 rounded p-3">
                <div><strong>Diferencias:</strong> {diff.diferencias.length === 0 ? 'ninguna' :
                  diff.diferencias.map((d) => `${d.campo}: ${d.antes} → ${d.despues}`).join(' · ')}
                  {diff.cambio_bloque && <span className="ml-2 text-amber-800 font-semibold">(cambio de bloque)</span>}
                </div>
                <div><strong>Motivo:</strong> {diff.motivo.length ? diff.motivo.map((m) => `${m.motivo} (${m.actor}, ${m.fecha})`).join(' · ') : 'sin registro'}</div>
                <div><strong>Autorización:</strong> {diff.autorizacion ? `${diff.autorizacion.autoridad}, ${diff.autorizacion.fecha}: "${diff.autorizacion.fundamento}"` : 'pendiente de aprobación'}</div>
              </div>
            </>
          )}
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
