import React from 'react';
import { CheckCircle2, ShieldCheck, FileText, CircleDashed, Clock } from 'lucide-react';

type Estado = 'Implementado' | 'Parcial' | 'Pendiente';

// Las pruebas nombradas existen en backend/tests y se ejecutan con pytest.
// "Sin prueba automatizada" indica que la función no tiene una prueba que la verifique.
export const TrazabilidadView: React.FC = () => {
  const matriz: { rf: string; msv: string; obj: string; pantalla: string; prueba: string; estado: Estado }[] = [
    { rf: 'RF01', msv: 'S1 (Operación)', obj: 'OE1: Necesidades curriculares', pantalla: 'Catálogo de Asignaturas (/catalogo)', prueba: 'test_PT43_catalogo_59_de_59_conforme_con_la_planilla', estado: 'Implementado' },
    { rf: 'RF02', msv: 'S1 (Operación)', obj: 'OE1: Solicitud formal de docencia', pantalla: 'Solicitudes Docentes (/solicitudes)', prueba: 'test_prestador_no_emite_solicitudes_pero_responde', estado: 'Implementado' },
    { rf: 'RF03', msv: 'S1 / S2', obj: 'OE2: Factibilidad y disponibilidad', pantalla: 'Bandeja Prestadores (/prestadores)', prueba: 'test_docente_no_confirmado', estado: 'Implementado' },
    { rf: 'RF04', msv: 'S2 (Coordinación)', obj: 'OE2: Programación de sesiones', pantalla: 'Grilla Semanal (/grilla)', prueba: 'test_intervalos_contiguos_sin_solapamiento', estado: 'Implementado' },
    { rf: 'RF05', msv: 'S2 (Coordinación)', obj: 'OE2: Detección activa H01–H06', pantalla: 'Panel de Conflictos (/grilla)', prueba: 'test_conflictos_detecta_h02_y_h05', estado: 'Implementado' },
    { rf: 'RF06', msv: 'S2 (Coordinación)', obj: 'OE2: Conciliación de alternativas', pantalla: 'Buscador Alternativas (/grilla)', prueba: 'test_PT46_avance_mixto_5081_5102_H06_se_resuelve_moviendo_bloque', estado: 'Implementado' },
    { rf: 'RF07', msv: 'S2 -> S3', obj: 'OE3: Escalamiento residual', pantalla: 'Canal Algedónico (/algedonico)', prueba: 'test_escalamiento_ordinario_no_omite_instancias', estado: 'Implementado' },
    { rf: 'RF08', msv: 'S3 (Control)', obj: 'OE3: Validación de versiones', pantalla: 'Control de Versiones (/versiones)', prueba: 'test_coordinador_no_aprueba_y_autoridad_no_envia_a_revision', estado: 'Implementado' },
    { rf: 'RF09', msv: 'S3 / S5', obj: 'OE3: Una programación vigente por período', pantalla: 'Publicación del período (/versiones)', prueba: 'test_una_sola_programacion_vigente_por_periodo', estado: 'Implementado' },
    { rf: 'RF10', msv: 'S3* (Auditoría)', obj: 'OE3: Comparación, motivo, autorización y aviso', pantalla: 'Diff Visual (/versiones)', prueba: 'test_PT57_cambio_publicado_genera_version_diff_aviso_y_log', estado: 'Implementado' },
    { rf: 'RF11', msv: 'S4 (Inteligencia)', obj: 'OE4: KPI K3–K7, filtros S1/período/corte', pantalla: 'Indicadores (/kpi)', prueba: 'test_PT54_filtros_por_escuela_y_periodo_coinciden_con_sql_de_control', estado: 'Implementado' },
    { rf: 'RF12', msv: 'Consulta Estudiantil', obj: 'OE1: Simulación sin matrícula', pantalla: 'Simulación Estudiantil (/simulacion)', prueba: 'Sin prueba automatizada (pantalla demostrativa con datos fijos)', estado: 'Parcial' },
    { rf: 'RF13', msv: 'Algedónico S5', obj: 'OE3: Disparo automático, vía directa, recepción y cierre', pantalla: 'Canal Algedónico (/algedonico)', prueba: 'test_PT55_disparo_automatico_unico_con_reloj_simulado', estado: 'Implementado' },
    { rf: 'RF14', msv: 'Estudiante / Registro', obj: 'OE1: Consulta de cupo al corte', pantalla: 'Pendiente (módulo M5)', prueba: 'Prueba de aceptación A09 pendiente', estado: 'Pendiente' },
    { rf: 'RF15', msv: 'Estudiante / Registro', obj: 'OE1: Requisitos y elegibilidad al corte', pantalla: 'Pendiente (módulo M5)', prueba: 'Prueba de aceptación A09 pendiente', estado: 'Pendiente' },
    { rf: 'RF16', msv: 'Estudiante / Escuela', obj: 'OE1: Solicitud de ajuste y seguimiento del caso', pantalla: 'Pendiente (módulo M5)', prueba: 'Prueba de aceptación A10 pendiente', estado: 'Pendiente' },
  ];

  const estilo: Record<Estado, { clase: string; icono: React.ReactNode }> = {
    Implementado: { clase: 'bg-emerald-100 text-emerald-800', icono: <CheckCircle2 className="w-3 h-3 text-emerald-600" /> },
    Parcial: { clase: 'bg-amber-100 text-amber-800', icono: <CircleDashed className="w-3 h-3 text-amber-600" /> },
    Pendiente: { clase: 'bg-slate-200 text-slate-700', icono: <Clock className="w-3 h-3 text-slate-500" /> },
  };
  const cuenta = (e: Estado) => matriz.filter((m) => m.estado === e).length;

  return (
    <div className="space-y-4">
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-[10px] font-bold bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
              Auditoría y Trazabilidad · Sección 8.13
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Vínculo demostrable entre Requisitos, MSV, Pantalla y Pruebas
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900 mt-1">
            Matriz de Trazabilidad del Diseño (RF01–RF16)
          </h1>
        </div>
        <div className="flex gap-2 text-[11px] font-semibold">
          <span className="bg-emerald-100 text-emerald-800 px-2 py-1 rounded">{cuenta('Implementado')} implementados</span>
          <span className="bg-amber-100 text-amber-800 px-2 py-1 rounded">{cuenta('Parcial')} parciales</span>
          <span className="bg-slate-200 text-slate-700 px-2 py-1 rounded">{cuenta('Pendiente')} pendientes</span>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-50 text-slate-700 text-[11px] font-bold uppercase tracking-wider border-b border-slate-200">
                <th className="py-2.5 px-3">Requisito</th>
                <th className="py-2.5 px-3">Función MSV</th>
                <th className="py-2.5 px-3">Objetivo Específico</th>
                <th className="py-2.5 px-3">Pantalla / Componente</th>
                <th className="py-2.5 px-3">Prueba Automatizada Asociada</th>
                <th className="py-2.5 px-3 text-center">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {matriz.map((m, idx) => (
                <tr key={idx} className="hover:bg-slate-50/80 transition">
                  <td className="py-2.5 px-3 font-mono font-bold text-blue-900">{m.rf}</td>
                  <td className="py-2.5 px-3 font-semibold text-slate-800">{m.msv}</td>
                  <td className="py-2.5 px-3 text-slate-600">{m.obj}</td>
                  <td className="py-2.5 px-3 font-medium text-slate-700">{m.pantalla}</td>
                  <td className="py-2.5 px-3 font-mono text-[11px] text-slate-500">{m.prueba}</td>
                  <td className="py-2.5 px-3 text-center">
                    <span className={`${estilo[m.estado].clase} text-[10px] font-bold px-2 py-0.5 rounded flex items-center justify-center space-x-1 w-24 mx-auto`}>
                      {estilo[m.estado].icono}
                      <span>{m.estado}</span>
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
