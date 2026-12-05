import React, { useState } from 'react';
import { HelpCircle, ChevronDown, ChevronUp } from 'lucide-react';

/** Ayuda contextual desplegable (mejora derivada del ítem 4 del SUS: "necesitaría ayuda técnica"). */
export const Ayuda: React.FC<{ titulo: string; children: React.ReactNode; abiertaInicial?: boolean }> = ({
  titulo, children, abiertaInicial = false,
}) => {
  const [abierta, setAbierta] = useState(abiertaInicial);
  return (
    <div className="bg-sky-50 border border-sky-200 rounded-lg text-xs text-sky-950">
      <button
        onClick={() => setAbierta(!abierta)}
        aria-expanded={abierta}
        className="w-full flex items-center justify-between px-3 py-2 font-semibold hover:bg-sky-100/60 rounded-lg"
      >
        <span className="flex items-center gap-1.5">
          <HelpCircle className="w-4 h-4 text-sky-700" />
          {titulo}
        </span>
        {abierta ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
      </button>
      {abierta && <div className="px-3 pb-3 pt-0.5 space-y-1.5 leading-relaxed">{children}</div>}
    </div>
  );
};

export const TEXTOS_AYUDA = {
  choque: (
    <>
      <p><strong>¿Qué es un choque (tope)?</strong> Dos clases que ocupan el mismo día y bloque y que no pueden ocurrir a la vez: el mismo docente (H01), la misma sala (H02) o dos asignaturas que un estudiante debe cursar juntas (H06).</p>
      <p><strong>Bloqueante</strong> (rojo) impide aprobar y publicar. <strong>Condicionada</strong> (ámbar) requiere una decisión según la política aprobada.</p>
      <p>Las alternativas ya se probaron contra todas las reglas. Un tope entre asignaturas se resuelve moviendo el horario; cambiar de sala no lo resuelve.</p>
    </>
  ),
  cupos: (
    <p><strong>Cupos y capacidad:</strong> cada clase muestra la sala y los cupos ofrecidos. Si los cupos superan la capacidad de la sala aparece H05 (bloqueante): hay que cambiar a una sala con capacidad suficiente; el sistema no baja los cupos por su cuenta.</p>
  ),
  nc: (
    <>
      <p><strong>N/C (no calculable):</strong> el indicador no tiene población a la fecha de corte (por ejemplo, ningún plazo ha vencido). No se muestra 0 % porque sería un dato falso; el motivo aparece en la tarjeta.</p>
      <p><strong>Semáforo:</strong> verde cumple la meta del piloto, rojo no la cumple y gris es N/C. Las metas son del piloto, no metas oficiales ULS.</p>
    </>
  ),
  rolEstudiante: (
    <p><strong>Rol estudiante:</strong> puede consultar la programación publicada, los indicadores y los avisos de cambio. No puede aprobar, publicar, conciliar ni responder solicitudes: esas acciones no se muestran y el servidor las rechaza.</p>
  ),
  simulador: (
    <p><strong>Simulador:</strong> elige asignaturas para ver si sus horarios publicados se cruzan. Es solo una consulta: no reserva cupos ni inscribe.</p>
  ),
};
