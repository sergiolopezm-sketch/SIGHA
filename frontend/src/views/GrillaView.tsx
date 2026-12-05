import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { SesionGrilla, Conflicto } from '../types';
import { useRol, puede, SinPermiso, esSoloLectura } from '../permisos';
import { Ayuda, TEXTOS_AYUDA } from '../components/Ayuda';
import {
  Calendar, AlertTriangle, CheckCircle, Play, Sparkles,
  ChevronRight, ChevronLeft, MapPin, User, Users, RefreshCw, X
} from 'lucide-react';

const BLOQUES_ULS = [
  { num: 1, label: '[01]', inicio: '08:00', fin: '08:45' },
  { num: 2, label: '[02]', inicio: '08:45', fin: '09:30' },
  { num: 3, label: '[03]', inicio: '09:45', fin: '10:30' },
  { num: 4, label: '[04]', inicio: '10:30', fin: '11:15' },
  { num: 5, label: '[05]', inicio: '11:30', fin: '12:15' },
  { num: 6, label: '[06]', inicio: '12:15', fin: '13:00' },
  { num: 7, label: '[07]', inicio: '14:30', fin: '15:15' },
  { num: 8, label: '[08]', inicio: '15:15', fin: '16:00' },
  { num: 9, label: '[09]', inicio: '16:15', fin: '17:00' },
  { num: 10, label: '[10]', inicio: '17:00', fin: '17:45' },
  { num: 11, label: '[11]', inicio: '18:00', fin: '18:45' },
  { num: 12, label: '[12]', inicio: '18:45', fin: '19:30' },
  { num: 13, label: '[13]', inicio: '19:30', fin: '20:15' },
  { num: 14, label: '[14]', inicio: '20:15', fin: '21:00' },
];

const DIAS = ['LUNES', 'MARTES', 'MIERCOLES', 'JUEVES', 'VIERNES', 'SABADO'];

export const GrillaView: React.FC = () => {
  const [sesiones, setSesiones] = useState<SesionGrilla[]>([]);
  const [conflictos, setConflictos] = useState<Conflicto[]>([]);
  const [nivelFiltro, setNivelFiltro] = useState<number | undefined>(undefined);
  const [mostrarPanelConflictos, setMostrarPanelConflictos] = useState<boolean>(true);
  const [cargando, setCargando] = useState<boolean>(true);
  const [mensajeAccion, setMensajeAccion] = useState<string | null>(null);
  const [errorAccion, setErrorAccion] = useState<string | null>(null);
  const rol = useRol();

  const cargarDatos = async () => {
    setCargando(true);
    try {
      const [sesData, confData] = await Promise.all([
        api.getGrilla(nivelFiltro),
        api.getConflictos()
      ]);
      setSesiones(sesData);
      setConflictos(confData);
    } catch (e) {
      console.error(e);
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    cargarDatos();
  }, [nivelFiltro]);

  const ejecutarAccion = async (accion: () => Promise<string>) => {
    setCargando(true);
    setErrorAccion(null);
    try {
      setMensajeAccion(await accion());
      await cargarDatos();
    } catch (e: any) {
      setErrorAccion(e.message || 'No se pudo completar la acción.');
    } finally {
      setCargando(false);
    }
  };

  const handleEjecutarCasoDemo = () =>
    ejecutarAccion(async () => (await api.ejecutarCasoDemo()).mensaje);

  const handleGenerarNivel10 = () =>
    ejecutarAccion(async () => {
      const res = await api.generarNivel(10);
      setNivelFiltro(10);
      return `Generadas exitosamente ${res.asignaturas_programadas.length} asignaturas para el 10º Nivel sin cruces.`;
    });

  const handleConciliar = (sesionId: number, alt: any) =>
    ejecutarAccion(async () => {
      await api.conciliarConflicto({
        sesion_id: sesionId,
        nuevo_dia: alt.dia,
        nueva_hora_inicio: alt.hora_inicio,
        nueva_hora_fin: alt.hora_fin,
        nuevo_bloque_inicio: alt.bloque_inicio,
        nuevo_bloque_fin: alt.bloque_fin,
        nueva_sala_id: alt.sala_id,
        motivo: `Conciliación S2 aplicando alternativa: ${alt.descripcion}`
      });
      return `Conflicto conciliado: ${alt.descripcion}`;
    });

  return (
    <div className="space-y-4">
      {/* Barra superior de herramientas S2 */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
              S2 Coordinación · RF04, RF05, RF06
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Estructura canónica ULS (14 bloques pedagógicos de 45 min)
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Grilla Semanal Horaria y Detección en Tiempo Real
          </h1>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          {/* Selector de Nivel */}
          <div className="flex items-center space-x-1 text-xs">
            <span className="font-semibold text-slate-600">Nivel:</span>
            <select
              value={nivelFiltro ?? ''}
              onChange={(e) => setNivelFiltro(e.target.value ? Number(e.target.value) : undefined)}
              className="bg-slate-50 border border-slate-300 rounded px-2.5 py-1.5 text-xs text-slate-700 font-medium focus:ring-1 focus:ring-blue-600"
            >
              <option value="">Todos los Niveles (1º al 12º)</option>
              {Array.from({ length: 12 }, (_, i) => i + 1).map((n) => (
                <option key={n} value={n}>{n}º Semestre</option>
              ))}
            </select>
          </div>

          {/* Botón Caso Demostrativo */}
          {puede(rol, 'ejecutar_caso_demo') && (
          <button
            onClick={handleEjecutarCasoDemo}
            className="flex items-center space-x-1.5 bg-amber-600 hover:bg-amber-500 text-white text-xs font-bold px-3 py-1.5 rounded-lg shadow transition"
            title="Ejecuta el flujo completo: detección de colisión H02 -> Conciliación S2 -> Publicación v2"
          >
            <Play className="w-3.5 h-3.5" />
            <span>Caso Demo Clave (H02)</span>
          </button>
          )}

          {/* Botón Generar 10º Nivel (Petición Usuario) */}
          {puede(rol, 'generar_grilla') && (
          <button
            onClick={handleGenerarNivel10}
            className="flex items-center space-x-1.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold px-3 py-1.5 rounded-lg shadow transition"
            title="Genera automáticamente la propuesta horaria de las 6 asignaturas del 10º nivel sin colisiones"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Generar 10º Nivel</span>
          </button>
          )}

          {/* Toggle Panel Conflictos */}
          <button
            onClick={() => setMostrarPanelConflictos(!mostrarPanelConflictos)}
            className={`flex items-center space-x-1 text-xs font-semibold px-3 py-1.5 rounded-lg border transition ${
              conflictos.length > 0
                ? 'bg-red-50 text-red-700 border-red-300 hover:bg-red-100'
                : 'bg-emerald-50 text-emerald-700 border-emerald-300 hover:bg-emerald-100'
            }`}
          >
            <AlertTriangle className="w-3.5 h-3.5" />
            <span>{conflictos.length} Conflictos</span>
          </button>
        </div>
      </div>

      <Ayuda titulo="Ayuda: choques, cupos y alternativas" abiertaInicial={esSoloLectura(rol)}>
        {TEXTOS_AYUDA.choque}
        {TEXTOS_AYUDA.cupos}
        {esSoloLectura(rol) && TEXTOS_AYUDA.rolEstudiante}
      </Ayuda>

      {/* Banner de Mensaje de Acción */}
      {mensajeAccion && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs p-3 rounded-lg flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <CheckCircle className="w-4 h-4 text-emerald-600" />
            <span>{mensajeAccion}</span>
          </div>
          <button onClick={() => setMensajeAccion(null)} className="text-emerald-700 hover:text-emerald-900">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {errorAccion && (
        <div className="bg-red-50 border border-red-200 text-red-800 text-xs p-3 rounded-lg flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <AlertTriangle className="w-4 h-4 text-red-600" />
            <span>{errorAccion}</span>
          </div>
          <button onClick={() => setErrorAccion(null)} className="text-red-700 hover:text-red-900">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Layout Principal: Grilla + Panel Lateral de Conflictos */}
      <div className="flex gap-4 items-start">
        {/* Contenedor Grilla Semanal */}
        <div className="flex-1 bg-white rounded-xl border border-slate-200 shadow-sm overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="bg-gradient-to-r from-[#002447] to-[#003366] text-white text-[11px] uppercase tracking-wider">
                <th className="p-2.5 w-24 text-center border-r border-blue-900 font-bold">Bloque</th>
                {DIAS.map((dia) => (
                  <th key={dia} className="p-2.5 text-center border-r border-blue-900 font-bold last:border-r-0">
                    {dia}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {BLOQUES_ULS.map((bloque) => {
                const esAlmuerzo = bloque.num === 6; // después del bloque 6 viene almuerzo
                return (
                  <React.Fragment key={bloque.num}>
                    <tr className="hover:bg-slate-50/50 transition">
                      {/* Columna Bloque Horario */}
                      <td className="p-2 text-center bg-slate-50 font-mono text-[11px] border-r border-slate-200">
                        <div className="font-bold text-slate-800">{bloque.label}</div>
                        <div className="text-[10px] text-slate-500">{bloque.inicio} - {bloque.fin}</div>
                      </td>

                      {/* Celdas por Día */}
                      {DIAS.map((dia) => {
                        // Buscar sesiones que caen en este día y bloque
                        const sesionesEnCelda = sesiones.filter(
                          (s) => s.dia === dia && bloque.num >= s.bloque_inicio && bloque.num <= s.bloque_fin
                        );

                        return (
                          <td key={dia} className="p-1 border-r border-slate-100 last:border-r-0 align-top min-w-[130px] h-14">
                            {sesionesEnCelda.map((ses) => {
                              // Verificar si esta sesión tiene conflictos
                              const tieneConflicto = conflictos.some(
                                (c) => c.sesiones_involucradas.includes(ses.asignatura_nombre) && c.dia === dia
                              );

                              return (
                                <div
                                  key={ses.id}
                                  className={`p-1.5 rounded border text-[11px] mb-1 shadow-2xs leading-tight transition ${
                                    tieneConflicto
                                      ? 'bg-red-50 border-red-300 text-red-900'
                                      : 'bg-blue-50/80 border-blue-200 text-blue-950 hover:border-blue-400'
                                  }`}
                                >
                                  <div className="font-bold truncate flex items-center justify-between">
                                    <span title={ses.asignatura_nombre}>{ses.asignatura_nombre}</span>
                                    <span className="text-[9px] bg-white/70 px-1 rounded font-mono font-normal">
                                      Sec {ses.seccion_numero}
                                    </span>
                                  </div>

                                  <div className="flex items-center text-[10px] text-slate-600 mt-1 truncate">
                                    <MapPin className="w-2.5 h-2.5 mr-1 text-slate-400 flex-shrink-0" />
                                    <span>{ses.sala_codigo}</span>
                                    <span className="text-[9px] text-slate-400 ml-1">({ses.cupo} cupos)</span>
                                  </div>

                                  <div className="flex items-center text-[10px] text-slate-600 truncate">
                                    <User className="w-2.5 h-2.5 mr-1 text-slate-400 flex-shrink-0" />
                                    <span title={ses.docente_alias}>{ses.docente_alias}</span>
                                  </div>
                                </div>
                              );
                            })}
                          </td>
                        );
                      })}
                    </tr>

                    {/* Fila separadora de Almuerzo institucional */}
                    {esAlmuerzo && (
                      <tr className="bg-amber-50/60 border-y border-amber-200">
                        <td colSpan={7} className="py-1 px-4 text-center text-[10px] font-semibold text-amber-900 tracking-wider">
                          PAUSA INSTITUCIONAL / ALMUERZO CAMPUS ULS (13:00 - 14:30)
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Panel Lateral de Conflictos (Colapsable y NO invasivo) */}
        {mostrarPanelConflictos && (
          <div className="w-80 bg-white rounded-xl border border-slate-200 shadow-sm p-4 flex-shrink-0 space-y-3 sticky top-24 max-h-[85vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-100 pb-2">
              <div className="flex items-center space-x-1.5">
                <AlertTriangle className="w-4 h-4 text-amber-600" />
                <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
                  Panel de Conflictos (S2)
                </h3>
              </div>
              <button
                onClick={() => setMostrarPanelConflictos(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {conflictos.length === 0 ? (
              <div className="text-center py-8">
                <CheckCircle className="w-8 h-8 text-emerald-500 mx-auto mb-2" />
                <div className="text-xs font-bold text-slate-800">Cero Conflictos Detectados</div>
                <div className="text-[11px] text-slate-500 mt-1">
                  La grilla horaria se encuentra validada sin colisiones de aulas, docentes ni cohortes obligatorias.
                </div>
              </div>
            ) : (
              <div className="space-y-3">
                {conflictos.map((conf, idx) => (
                  <div
                    key={idx}
                    className={`p-3 rounded-lg border text-xs space-y-2 ${
                      conf.severidad === 'bloqueante'
                        ? 'bg-red-50/70 border-red-200 text-red-950'
                        : 'bg-amber-50/70 border-amber-200 text-amber-950'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-[11px] text-red-800">
                        {conf.regla_codigo} · {conf.nombre_regla}
                      </span>
                      <span
                        className={`text-[9px] font-bold px-1.5 py-0.5 rounded uppercase ${
                          conf.severidad === 'bloqueante'
                            ? 'bg-red-200 text-red-900'
                            : 'bg-amber-200 text-amber-900'
                        }`}
                      >
                        {conf.severidad}
                      </span>
                    </div>

                    <p className="text-[11px] leading-snug font-medium text-slate-800">
                      {conf.descripcion}
                    </p>

                    <div className="text-[10px] text-slate-600">
                      <strong>Recurso:</strong> {conf.recursos_involucrados}
                    </div>

                    {/* Alternativas de Solución Generadas por el Motor */}
                    {conf.alternativas && conf.alternativas.length > 0 && (
                      <div className="pt-2 border-t border-slate-200/60 space-y-1.5">
                        <div className="text-[10px] font-bold text-slate-700 uppercase">
                          Alternativas Sugeridas (S2):
                        </div>
                        {conf.alternativas.map((alt, aIdx) => (
                          <div
                            key={aIdx}
                            className="bg-white p-2 rounded border border-slate-200 text-[10px] flex items-center justify-between gap-1 shadow-2xs"
                          >
                            <span className="text-slate-700 leading-tight">
                              {alt.descripcion}
                              {alt.advertencias && alt.advertencias.length > 0 && (
                                <span className="block text-amber-700">Deja pendiente: {alt.advertencias.join(', ')}</span>
                              )}
                            </span>
                            {/* Solo alternativas concretas (con franja o sala) se pueden aplicar */}
                            {alt.dia && conf.sesion_objetivo_id ? (
                              puede(rol, 'conciliar_conflicto') ? (
                                <button
                                  onClick={() => handleConciliar(conf.sesion_objetivo_id as number, alt)}
                                  className="bg-blue-600 hover:bg-blue-700 text-white font-bold px-2 py-0.5 rounded text-[9px] flex-shrink-0 transition"
                                >
                                  Aplicar
                                </button>
                              ) : (
                                <SinPermiso accion="conciliar_conflicto" compacto />
                              )
                            ) : null}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
