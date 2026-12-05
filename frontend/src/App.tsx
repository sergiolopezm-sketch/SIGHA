import React, { useState, useEffect } from 'react';
import { RolUsuario, AlertaAlgedonicaData, SesionUsuario } from './types';
import { api, setRolApi, setTokenApi } from './api';
import { RolContext, AvisoSoloLectura } from './permisos';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { InicioView } from './views/InicioView';
import { CatalogoView } from './views/CatalogoView';
import { SolicitudesView } from './views/SolicitudesView';
import { PrestadoresView } from './views/PrestadoresView';
import { DisponibilidadView } from './views/DisponibilidadView';
import { GrillaView } from './views/GrillaView';
import { VersionesView } from './views/VersionesView';
import { KpiView } from './views/KpiView';
import { MsvView } from './views/MsvView';
import { TrazabilidadView } from './views/TrazabilidadView';
import { SimulacionView } from './views/SimulacionView';
import { EtlView } from './views/EtlView';
import { AlgedonicoModal } from './views/AlgedonicoModal';

export const App: React.FC = () => {
  // Enlaces directos: #grilla abre una vista y ?rol=usuario_consulta fija el rol inicial
  // (#expediente abre el canal algedónico con el expediente activo desplegado)
  const hashInicial = window.location.hash.replace('#', '') || 'inicio';
  // (#comparar abre Control de versiones con el comparador desplegado)
  const vistaInicial = hashInicial === 'expediente' ? 'algedonico' : hashInicial === 'comparar' ? 'versiones' : hashInicial;
  const rolInicial = (new URLSearchParams(window.location.search).get('rol') as RolUsuario) || 'coordinador_s2';
  const [vistaActual, setVistaActualState] = useState<string>(vistaInicial);
  const [rolActual, setRolActual] = useState<RolUsuario>(() => {
    setRolApi(rolInicial);
    return rolInicial;
  });

  const setVistaActual = (vista: string) => {
    window.history.replaceState(null, '', `${window.location.search}#${vista}`);
    setVistaActualState(vista);
  };
  const [alertaAlgedonica, setAlertaAlgedonica] = useState<AlertaAlgedonicaData | null>(null);
  const [modalAlgedonicoAbierto, setModalAlgedonicoAbierto] = useState<boolean>(hashInicial === 'expediente');

  const cargarAlerta = async () => {
    try {
      const data = await api.getAlgedonico();
      setAlertaAlgedonica(data);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    cargarAlerta();
  }, []);

  const cambiarRol = (rol: RolUsuario) => {
    setRolApi(rol);
    setRolActual(rol);
  };

  // Sesión autenticada de prueba: el rol queda fijado por la cuenta
  const [sesion, setSesion] = useState<SesionUsuario | null>(null);
  const cambiarSesion = (s: SesionUsuario | null) => {
    setTokenApi(s ? s.token : null);
    setSesion(s);
    if (s) cambiarRol(s.rol);
  };

  return (
    <RolContext.Provider value={rolActual}>
    <div className="min-h-screen flex flex-col bg-slate-50 font-sans">
      <Header
        rolActual={rolActual}
        onCambiarRol={cambiarRol}
        sesion={sesion}
        onSesion={cambiarSesion}
        alertaAlgedonica={alertaAlgedonica}
        onAbrirAlgedonico={() => setModalAlgedonicoAbierto(true)}
      />

      <div className="flex-1 flex overflow-hidden">
        <Sidebar
          vistaActual={vistaActual}
          onSeleccionarVista={setVistaActual}
        />

        <main key={rolActual} className="flex-1 overflow-y-auto p-6 space-y-4">
          <AvisoSoloLectura />
          {vistaActual === 'inicio' && (
            <InicioView
              onNavegar={setVistaActual}
              alerta={alertaAlgedonica}
            />
          )}
          {vistaActual === 'catalogo' && <CatalogoView />}
          {vistaActual === 'solicitudes' && <SolicitudesView />}
          {vistaActual === 'prestadores' && <PrestadoresView />}
          {vistaActual === 'disponibilidad' && <DisponibilidadView />}
          {vistaActual === 'grilla' && <GrillaView />}
          {vistaActual === 'versiones' && <VersionesView />}
          {vistaActual === 'kpi' && <KpiView />}
          {vistaActual === 'msv' && <MsvView onNavegar={setVistaActual} />}
          {vistaActual === 'simulacion' && <SimulacionView />}
          {vistaActual === 'etl' && <EtlView />}
          {vistaActual === 'trazabilidad' && <TrazabilidadView />}
          {vistaActual === 'algedonico' && (
            <div className="bg-white p-6 rounded-xl border border-slate-200">
              <h2 className="text-lg font-bold text-red-900 mb-2">Canal Algedónico (S5)</h2>
              <p className="text-xs text-slate-600 mb-4">
                Señal de dolor organizacional para bloqueos críticos. Se distingue del escalamiento ordinario
                S2 → S3 → S5: ante un riesgo que no admite espera, la alerta extraordinaria llega directamente a S5.
              </p>
              {alertaAlgedonica && alertaAlgedonica.activo ? (
                <button
                  onClick={() => setModalAlgedonicoAbierto(true)}
                  className="bg-red-600 hover:bg-red-700 text-white text-xs font-bold px-4 py-2 rounded-lg"
                >
                  Abrir Expediente Activo ({alertaAlgedonica.nivel_actual})
                </button>
              ) : (
                <div className="text-emerald-700 text-xs font-semibold">Cero alertas activas en el canal algedónico.</div>
              )}
            </div>
          )}
        </main>
      </div>

      {modalAlgedonicoAbierto && alertaAlgedonica && alertaAlgedonica.activo && (
        <AlgedonicoModal
          alerta={alertaAlgedonica}
          onCerrar={() => setModalAlgedonicoAbierto(false)}
          onActualizar={cargarAlerta}
        />
      )}
    </div>
    </RolContext.Provider>
  );
};

export default App;
