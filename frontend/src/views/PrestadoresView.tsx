import React, { useEffect, useState } from 'react';
import { api } from '../api';
import { SolicitudDocente } from '../types';
import { CheckSquare, Check, AlertTriangle, X, User } from 'lucide-react';
import { useRol, puede, SinPermiso } from '../permisos';

export const PrestadoresView: React.FC = () => {
  const rol = useRol();
  const [solicitudes, setSolicitudes] = useState<SolicitudDocente[]>([]);
  const [cargando, setCargando] = useState<boolean>(true);

  const cargar = async () => {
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
    cargar();
  }, []);

  const handleResponder = async (reqId: number, factibilidad: string) => {
    try {
      await api.responderSolicitud({
        requerimiento_id: reqId,
        factibilidad: factibilidad,
        docente_sugerido_id: 1, // Docente sintético de prueba
        recursos_ofrecidos: "Disponibilidad completa en franjas matutinas",
        responsable: "Jefe de Departamento Prestador"
      });
      alert(`Respuesta registrada como '${factibilidad}'.`);
      await cargar();
    } catch (e: any) {
      alert(e.message || 'Error al responder requerimiento');
    }
  };

  return (
    <div className="space-y-4">
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded">
              Unidad Prestadora · RF03
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Gestión de factibilidad y oferta de recursos docentes
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Bandeja de Entrada de Departamentos Prestadores
          </h1>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {solicitudes.map((sol) => (
          <div key={sol.id} className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between space-y-3">
            <div>
              <div className="flex items-center justify-between text-xs">
                <span className="font-mono font-bold text-blue-900">{sol.asignatura_codigo}</span>
                <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase ${
                  sol.estado === 'respondido' ? 'bg-emerald-100 text-emerald-800' : 'bg-blue-100 text-blue-800'
                }`}>
                  {sol.estado}
                </span>
              </div>
              <h3 className="text-sm font-bold text-slate-900 mt-1">{sol.asignatura_nombre}</h3>
              <div className="text-xs text-slate-500 mt-0.5">
                Nivel {sol.nivel}º Semestre · Solicitante: Escuela de Ing. Civil
              </div>

              <div className="mt-3 p-2.5 bg-slate-50 rounded-lg text-xs space-y-1 text-slate-700">
                <div><strong>Horas solicitadas:</strong> {sol.horas_teoria}h Teoría / {sol.horas_lab}h Laboratorio</div>
                <div><strong>Cupo estimado:</strong> {sol.cupo_estimado} estudiantes</div>
                <div><strong>Fecha límite respuesta:</strong> {sol.fecha_limite}</div>
              </div>
            </div>

            <div className="pt-2 border-t border-slate-100 flex items-center justify-between gap-2">
              {!puede(rol, 'responder_solicitud') ? (
                <SinPermiso accion="responder_solicitud" />
              ) : (
              <>
              <button
                onClick={() => handleResponder(sol.id, 'confirmado')}
                className="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold py-1.5 rounded flex items-center justify-center space-x-1 transition"
              >
                <Check className="w-3.5 h-3.5" />
                <span>Confirmar</span>
              </button>
              <button
                onClick={() => handleResponder(sol.id, 'condicionado')}
                className="flex-1 bg-amber-600 hover:bg-amber-700 text-white text-xs font-bold py-1.5 rounded flex items-center justify-center space-x-1 transition"
              >
                <AlertTriangle className="w-3.5 h-3.5" />
                <span>Condicionar</span>
              </button>
              </>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
