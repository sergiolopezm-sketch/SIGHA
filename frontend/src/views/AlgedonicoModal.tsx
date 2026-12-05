import React from 'react';
import { AlertaAlgedonicaData } from '../types';
import { AlertOctagon, X, ArrowUpRight, CheckCircle2, ShieldAlert } from 'lucide-react';
import { api } from '../api';
import { useRol, puede, SinPermiso } from '../permisos';

interface AlgedonicoModalProps {
  alerta: AlertaAlgedonicaData;
  onCerrar: () => void;
  onActualizar: () => void;
}

export const AlgedonicoModal: React.FC<AlgedonicoModalProps> = ({
  alerta,
  onCerrar,
  onActualizar,
}) => {
  const rol = useRol();
  const [error, setError] = React.useState<string | null>(null);

  const ejecutar = async (accion: () => Promise<any>) => {
    setError(null);
    try {
      await accion();
      onActualizar();
    } catch (e: any) {
      setError(e.message || 'No se pudo registrar la acción.');
    }
  };

  const esDirecta = alerta.via === 'alerta_directa_s5';
  const [decision, setDecision] = React.useState('');

  return (
    <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-lg w-full overflow-hidden shadow-2xl border border-red-300 animate-in fade-in zoom-in-95 duration-150">
        <div className="bg-red-700 text-white p-4 flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <ShieldAlert className="w-5 h-5 text-amber-300" />
            <span className="font-bold text-sm tracking-wide">
              CANAL ALGEDÓNICO · EXPEDIENTE DE DOLOR ORGANIZACIONAL (RF13)
            </span>
          </div>
          <button onClick={onCerrar} className="text-white/80 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-5 space-y-4 text-xs">
          <div className="flex items-center justify-between bg-red-50 p-3 rounded-lg border border-red-200">
            <div>
              <div className="text-[10px] text-red-700 uppercase font-bold">Nivel de Escalamiento Actual:</div>
              <div className="text-base font-black text-red-900 mt-0.5">
                {alerta.nivel_actual === 'S2' ? 'Nivel S2 (Coordinación Horaria)' : alerta.nivel_actual === 'S3' ? 'Nivel S3 (Decanato / Control)' : 'Nivel S5 (Consejo de Facultad)'}
              </div>
            </div>
            <span className="text-[10px] bg-red-600 text-white font-bold px-2.5 py-1 rounded-full uppercase">
              {alerta.estado}
            </span>
          </div>

          <div className="space-y-1 text-slate-700">
            <div><strong>Asignatura Crítica:</strong> {alerta.asignatura_nombre} ({alerta.nivel}º Semestre ICI)</div>
            <div><strong>Motivo del Disparo:</strong> {alerta.motivo}</div>
            {alerta.regla_disparo && <div><strong>Regla automática:</strong> {alerta.regla_disparo}</div>}
            <div><strong>Fecha de disparo:</strong> {alerta.fecha_disparo}{alerta.periodo ? ` · Período ${alerta.periodo}` : ''}</div>
            {alerta.fecha_recepcion && (
              <div><strong>Recibida en S5:</strong> {alerta.fecha_recepcion} por {alerta.recibida_por}</div>
            )}
            <div><strong>Responsable Asignado:</strong> {alerta.responsable}</div>
            <div><strong>Alternativas Examinadas:</strong> {alerta.alternativas_examinadas || 'Evaluando reasignación docente y préstamo de espacio.'}</div>
          </div>

          <div className="text-[11px]">
            <strong>Vía de la alerta:</strong>{' '}
            {esDirecta ? (
              <span className="font-bold text-red-800">Alerta algedónica extraordinaria directa a S5</span>
            ) : (
              <span className="font-bold text-slate-800">Escalamiento ordinario S2 → S3 → S5</span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px] leading-snug">
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg text-slate-700">
              <div className="font-bold text-slate-900 mb-1">1. Escalamiento ordinario</div>
              Gestión regular de la incidencia: sube un nivel por vez (S2 → S3 → S5) y no omite instancias,
              solo si persiste la inviabilidad operativa.
            </div>
            <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-900">
              <div className="font-bold mb-1">2. Alerta algedónica extraordinaria</div>
              Señal de dolor ante un riesgo crítico que no admite esperar el escalamiento: salta S2 y S3 y llega
              directamente a S5 (Política / Consejo de Facultad), quedando registrada como vía directa.
            </div>
          </div>

          {error && (
            <div className="p-2 bg-red-50 border border-red-300 text-red-800 rounded text-[11px]">{error}</div>
          )}

          <div className="pt-2 border-t border-slate-100 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-2">
            {alerta.nivel_actual === 'S5' ? (
              !puede(rol, 'recibir_cerrar_alerta') ? (
                <span className="text-red-800 font-bold text-center flex-1">
                  Alerta en S5 (Consejo de Facultad){esDirecta ? ' · vía directa' : ' · vía ordinaria'}. Solo S5 la recibe y cierra.
                </span>
              ) : !alerta.fecha_recepcion ? (
                <button
                  onClick={() => ejecutar(() => api.recibirAlerta(alerta.id))}
                  className="flex-1 bg-red-700 hover:bg-red-800 text-white font-bold py-2 rounded-lg shadow"
                >
                  Acusar recibo en S5
                </button>
              ) : (
                <div className="flex-1 space-y-2">
                  <textarea
                    value={decision}
                    onChange={(e) => setDecision(e.target.value)}
                    placeholder="Decisión de S5 (obligatoria para cerrar el expediente)"
                    className="w-full border border-slate-300 rounded p-2 text-xs"
                    rows={2}
                  />
                  <button
                    onClick={() => ejecutar(() => api.cerrarAlerta(alerta.id, decision, 'Decisión del Consejo de Facultad'))}
                    disabled={!decision.trim()}
                    className="w-full bg-emerald-700 hover:bg-emerald-800 disabled:bg-slate-300 text-white font-bold py-2 rounded-lg"
                  >
                    Registrar decisión y cerrar
                  </button>
                </div>
              )
            ) : (
              <>
                {puede(rol, 'escalar_alerta') ? (
                  <button
                    onClick={() => ejecutar(() => api.escalarAlgedonico(alerta.id))}
                    className="flex-1 bg-slate-800 hover:bg-slate-700 text-white font-bold py-2 rounded-lg flex items-center justify-center space-x-1 shadow transition"
                  >
                    <ArrowUpRight className="w-4 h-4" />
                    <span>Escalamiento ordinario a {alerta.nivel_actual === 'S2' ? 'S3' : 'S5'}</span>
                  </button>
                ) : (
                  <SinPermiso accion="escalar_alerta" />
                )}
                {puede(rol, 'alerta_directa_s5') ? (
                  <button
                    onClick={() => ejecutar(() => api.alertaDirectaS5(alerta.id))}
                    className="flex-1 bg-red-600 hover:bg-red-700 text-white font-bold py-2 rounded-lg flex items-center justify-center space-x-1 shadow transition"
                  >
                    <AlertOctagon className="w-4 h-4" />
                    <span>Alerta directa a S5</span>
                  </button>
                ) : (
                  <SinPermiso accion="alerta_directa_s5" />
                )}
              </>
            )}
            <button
              onClick={onCerrar}
              className="px-4 py-2 border border-slate-300 rounded-lg text-slate-700 hover:bg-slate-100 transition font-semibold"
            >
              Cerrar Vista
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
