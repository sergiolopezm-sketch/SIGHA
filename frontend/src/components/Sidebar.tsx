import React from 'react';
import {
  Home, BookOpen, Send, CheckSquare, Calendar, Clock,
  FileCheck, BarChart3, BellRing, Network,
  UploadCloud, Search, CheckCircle2
} from 'lucide-react';

interface SidebarProps {
  vistaActual: string;
  onSeleccionarVista: (vista: string) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  vistaActual,
  onSeleccionarVista,
}) => {
  const menuItems = [
    { id: 'inicio', label: 'Inicio · Resumen', icon: Home, msv: 'General', rf: '' },
    { id: 'catalogo', label: 'Catálogo de Asignaturas', icon: BookOpen, msv: 'S1', rf: 'RF01' },
    { id: 'solicitudes', label: 'Solicitudes Docentes', icon: Send, msv: 'S1', rf: 'RF02' },
    { id: 'prestadores', label: 'Bandeja Prestadores', icon: CheckSquare, msv: 'S1/S2', rf: 'RF03' },
    { id: 'disponibilidad', label: 'Disponibilidad y Salas', icon: Clock, msv: 'S2', rf: 'RF03' },
    { id: 'grilla', label: 'Grilla y Conflictos', icon: Calendar, msv: 'S2', rf: 'RF04–RF07' },
    { id: 'versiones', label: 'Versiones y Diff Visual', icon: FileCheck, msv: 'S2/S3', rf: 'RF08–RF10' },
    { id: 'kpi', label: 'Indicadores y Analítica', icon: BarChart3, msv: 'S4', rf: 'RF11' },
    { id: 'algedonico', label: 'Canal Algedónico', icon: BellRing, msv: 'S5', rf: 'RF13' },
    { id: 'msv', label: 'Mapa MSV (Beer)', icon: Network, msv: 'MSV', rf: 'Cyber' },
    { id: 'simulacion', label: 'Simulación Estudiantil', icon: Search, msv: 'Consulta', rf: 'RF12' },
    { id: 'etl', label: 'Asistente ETL', icon: UploadCloud, msv: 'ETL', rf: 'Datos' },
    { id: 'trazabilidad', label: 'Trazabilidad del Diseño', icon: CheckCircle2, msv: 'Admin', rf: 'RF01–16' },
  ];

  return (
    <aside className="w-64 bg-[#001c38] text-slate-300 flex flex-col flex-shrink-0 min-h-screen border-r border-[#002f5c]">
      <div className="p-4 border-b border-[#002f5c] bg-[#00172e]">
        <div className="text-[10px] font-bold tracking-wider text-blue-300 uppercase flex items-center justify-between">
          <span>Menú Institucional</span>
          <span className="w-2 h-2 rounded-full bg-[#c8102e]" />
        </div>
        <div className="text-xs text-white font-semibold mt-0.5">
          Planificación Curricular ICI
        </div>
      </div>

      <nav className="flex-1 py-3 px-2 space-y-1 overflow-y-auto">
        {menuItems.map((item) => {
          const Icon = item.icon;
          const isActive = vistaActual === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onSeleccionarVista(item.id)}
              className={`w-full flex items-center justify-between px-3 py-2 text-xs font-medium rounded-lg transition-all ${
                isActive
                  ? 'bg-[#003366] text-white shadow-sm border-l-4 border-[#c8102e]'
                  : 'text-slate-300 hover:bg-[#00284d] hover:text-white'
              }`}
            >
              <div className="flex items-center space-x-2.5 truncate">
                <Icon className={`w-4 h-4 flex-shrink-0 ${isActive ? 'text-amber-400' : 'text-blue-300'}`} />
                <span className="truncate">{item.label}</span>
              </div>
              {item.msv && (
                <span
                  className={`text-[9px] font-bold px-1.5 py-0.5 rounded flex-shrink-0 ml-1 ${
                    isActive
                      ? 'bg-[#002244] text-blue-100 border border-blue-400/30'
                      : 'bg-[#002447] text-slate-400'
                  }`}
                >
                  {item.rf ? `${item.msv} · ${item.rf}` : item.msv}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      <div className="p-3 bg-[#001429] border-t border-[#002f5c] text-[10px] text-slate-400 leading-tight">
        <div className="font-semibold text-slate-200 flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-[#c8102e]" />
          <span>Plan Antiguo ICI (12 Niveles)</span>
        </div>
        <div className="text-slate-400 pl-3">59 Asignaturas Documentales</div>
        <div className="mt-1 text-slate-500 pl-3">Escuela Ing. Civil · FIULS</div>
      </div>
    </aside>
  );
};
