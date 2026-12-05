import React from 'react';
import { Network, ArrowRight, Shield, Zap, Eye, BarChart2, Layers } from 'lucide-react';

interface MsvViewProps {
  onNavegar: (vista: string) => void;
}

export const MsvView: React.FC<MsvViewProps> = ({ onNavegar }) => {
  const escuelasS1 = [
    { nombre: 'S1a · Ingeniería Civil', focal: true, desc: 'Unidad focal (ICI ULS) · 59 Asignaturas' },
    { nombre: 'S1b · Minas y Mecánica', focal: false, desc: 'Escuela S1 de la Facultad' },
    { nombre: 'S1c · Alimentos', focal: false, desc: 'Escuela S1 de la Facultad' },
    { nombre: 'S1d · Construcción', focal: false, desc: 'Escuela S1 de la Facultad' },
    { nombre: 'S1e · Arquitectura', focal: false, desc: 'Escuela S1 de la Facultad' },
  ];

  return (
    <div className="space-y-6">
      {/* Encabezado */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-pink-100 text-pink-800 px-2 py-0.5 rounded">
              Cibernética Organizacional · Stafford Beer
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Alineación estricta con el informe final del proyecto (FIULS)
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Mapa del Modelo de Sistema Viable (MSV)
          </h1>
        </div>
      </div>

      {/* Contenedor Gráfico Cybernético */}
      <div className="bg-[#0b192c] text-white p-6 rounded-2xl border border-blue-900 shadow-xl space-y-6">
        {/* Nivel S5: Política e Identidad Facultativa */}
        <div className="bg-slate-900/90 border border-blue-500/40 p-4 rounded-xl relative overflow-hidden">
          <div className="absolute top-0 right-0 bg-blue-600/30 text-blue-300 text-[10px] px-3 py-1 font-mono rounded-bl-lg font-bold">
            SUBSISTEMA 5 · CLAUSURA Y POLÍTICA
          </div>
          <div className="flex items-start justify-between">
            <div>
              <h2 className="text-sm font-bold text-blue-200 uppercase tracking-wider flex items-center gap-2">
                <Shield className="w-4 h-4 text-amber-400" />
                S5 · Política e Identidad de la Facultad (Decanato y Consejo)
              </h2>
              <p className="text-xs text-slate-300 mt-1 max-w-2xl leading-relaxed">
                Define las directrices institucionales, prioridades académicas y criterios de escalamiento crítico.
                <strong> Corrección del informe:</strong> S5 representa el nivel Facultad y no se confunde con la gerencia local de Escuela.
              </p>
            </div>
            <button
              onClick={() => onNavegar('algedonico')}
              className="bg-blue-600/40 hover:bg-blue-600 text-xs px-3 py-1.5 rounded border border-blue-400 text-blue-100 font-medium transition"
            >
              Políticas y Alertas →
            </button>
          </div>
        </div>

        {/* Nivel Dual: S4 (Inteligencia) y S3 (Control Interno) */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* S4 */}
          <div className="bg-slate-900/80 border border-indigo-500/30 p-4 rounded-xl flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between text-[10px] font-bold text-indigo-300 uppercase tracking-wider">
                <span>S4 · Inteligencia y Entorno</span>
                <BarChart2 className="w-4 h-4 text-indigo-400" />
              </div>
              <h3 className="text-xs font-bold text-white mt-1">Analítica y Escenarios Sintéticos</h3>
              <p className="text-[11px] text-slate-300 mt-1 leading-snug">
                Monitorea el entorno, la demanda prospectiva de cupos y la estabilidad de horarios publicados (K7). Genera simulaciones de carga para períodos futuros.
              </p>
            </div>
            <button
              onClick={() => onNavegar('kpi')}
              className="mt-3 text-[11px] text-indigo-300 hover:text-white font-semibold flex items-center"
            >
              Ver Indicadores y Analítica <ArrowRight className="w-3 h-3 ml-1" />
            </button>
          </div>

          {/* S3 */}
          <div className="bg-slate-900/80 border border-purple-500/30 p-4 rounded-xl flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between text-[10px] font-bold text-purple-300 uppercase tracking-wider">
                <span>S3 · Control y Gestión de Capacidad</span>
                <Layers className="w-4 h-4 text-purple-400" />
              </div>
              <h3 className="text-xs font-bold text-white mt-1">Gobernanza de Recursos y Aprobación</h3>
              <p className="text-[11px] text-slate-300 mt-1 leading-snug">
                Atiende los conflictos no conciliados por S2, autoriza excepciones formales de cupo o sala y aprueba la transición a versión oficial publicada.
              </p>
            </div>
            <button
              onClick={() => onNavegar('versiones')}
              className="mt-3 text-[11px] text-purple-300 hover:text-white font-semibold flex items-center"
            >
              Control de Versiones y Diff <ArrowRight className="w-3 h-3 ml-1" />
            </button>
          </div>
        </div>

        {/* Canal S3* (Auditoría Esporádica) */}
        <div className="bg-slate-950/80 border border-amber-500/30 p-3 rounded-lg flex items-center justify-between text-xs">
          <div className="flex items-center space-x-2">
            <Eye className="w-4 h-4 text-amber-400 flex-shrink-0" />
            <div>
              <span className="font-bold text-amber-300">S3* · Canal de Auditoría Esporádica e Independiente: </span>
              <span className="text-slate-300">
                Muestreo piloto configurable (10% de secciones modificadas tras publicación oficial, mínimo 5).
              </span>
            </div>
          </div>
          <button
            onClick={() => onNavegar('versiones')}
            className="text-[10px] bg-amber-900/40 text-amber-200 border border-amber-700/50 px-2.5 py-1 rounded hover:bg-amber-800 transition"
          >
            Ver Muestreo
          </button>
        </div>

        {/* Nivel S2: Coordinación Anti-Oscilatoria */}
        <div className="bg-blue-950/70 border border-cyan-500/40 p-4 rounded-xl flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
          <div>
            <div className="text-[10px] font-bold text-cyan-300 uppercase tracking-wider">
              S2 · Coordinación Horaria Transversal
            </div>
            <h3 className="text-xs font-bold text-white mt-0.5">
              Amortiguación de Conflictos y Conciliación (H01–H08)
            </h3>
            <p className="text-[11px] text-slate-300 mt-1 leading-snug max-w-xl">
              Elimina choques de docentes, salas simultáneas y topes entre obligatorias del mismo nivel. Ofrece alternativas compatibles antes de requerir escalamiento a S3.
            </p>
          </div>
          <button
            onClick={() => onNavegar('grilla')}
            className="bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold px-3.5 py-1.5 rounded-lg shadow transition flex-shrink-0"
          >
            Abrir Grilla S2 →
          </button>
        </div>

        {/* Nivel S1: Las cinco escuelas de la Facultad (S1a–S1e, Informe 3) */}
        <div className="space-y-2">
          <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
            S1 · Unidades Operativas (Las 5 Escuelas de la Facultad de Ingeniería ULS, S1a–S1e)
          </div>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-2">
            {escuelasS1.map((esc, i) => (
              <div
                key={i}
                className={`p-3 rounded-lg border text-xs flex flex-col justify-between ${
                  esc.focal
                    ? 'bg-blue-900/60 border-amber-400 text-white shadow-md ring-1 ring-amber-400/50'
                    : 'bg-slate-900/60 border-slate-700 text-slate-400'
                }`}
              >
                <div>
                  <div className="font-bold flex items-center justify-between">
                    <span className="truncate">{esc.nombre}</span>
                    {esc.focal && (
                      <span className="text-[9px] bg-amber-400 text-slate-950 font-black px-1 rounded">
                        FOCAL
                      </span>
                    )}
                  </div>
                  <div className="text-[10px] mt-1 text-slate-300">{esc.desc}</div>
                </div>
                {esc.focal && (
                  <button
                    onClick={() => onNavegar('catalogo')}
                    className="mt-2 text-[10px] text-amber-300 hover:underline font-semibold"
                  >
                    Ver Catálogo →
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Unidades Prestadoras (Departamentos) */}
        <div className="pt-2 border-t border-slate-800 text-[11px] text-slate-400 flex flex-col md:flex-row justify-between items-center gap-2">
          <div>
            <strong>Unidades Prestadoras de Servicio Docente:</strong> Dpto. Ciencias Básicas · Dpto. Ingeniería Industrial · Dpto. Computación · Dpto. Mecánica.
          </div>
          <button
            onClick={() => onNavegar('solicitudes')}
            className="text-blue-400 hover:underline"
          >
            Ver Circuito de Prestaciones →
          </button>
        </div>
      </div>
    </div>
  );
};
