/**
 * src/App.jsx
 * -----------
 * Root application component.
 *
 * Flow:
 *  1. On mount, fetch site list from GET /sites.
 *  2. When the user selects a site, fetch active modules from GET /modules?site={id}.
 *  3. When the user selects a module, fetch full details from GET /module/{id}.
 *  4. Render the ModuleCard with the merged detail object.
 */

import React, { useState, useEffect, useCallback } from 'react';
import { fetchSites, fetchModules, fetchModuleDetail } from './api/client';
import ModuleCard from './components/ModuleCard';

export default function App() {
  // ---- State ----
  const [sites, setSites]               = useState([]);
  const [selectedSite, setSelectedSite] = useState('');

  const [modules, setModules]               = useState([]);
  const [selectedModule, setSelectedModule] = useState('');

  const [moduleDetail, setModuleDetail] = useState(null);

  const [loadingSites,   setLoadingSites]   = useState(true);
  const [loadingModules, setLoadingModules] = useState(false);
  const [loadingDetail,  setLoadingDetail]  = useState(false);

  const [siteError,   setSiteError]   = useState('');
  const [moduleError, setModuleError] = useState('');
  const [detailError, setDetailError] = useState('');

  // ---- 1. Load sites on mount ----
  useEffect(() => {
    setLoadingSites(true);
    setSiteError('');
    fetchSites()
      .then(data => setSites(data.sites ?? []))
      .catch(err => setSiteError(err.message))
      .finally(() => setLoadingSites(false));
  }, []);

  // ---- 2. Load modules when site changes ----
  const handleSiteChange = useCallback((e) => {
    const siteId = e.target.value;
    setSelectedSite(siteId);
    setModules([]);
    setSelectedModule('');
    setModuleDetail(null);
    setModuleError('');
    setDetailError('');

    if (!siteId) return;

    setLoadingModules(true);
    fetchModules(Number(siteId))
      .then(data => setModules(data.modules ?? []))
      .catch(err => setModuleError(err.message))
      .finally(() => setLoadingModules(false));
  }, []);

  // ---- 3. Load module detail when module changes ----
  const handleModuleChange = useCallback((e) => {
    const modId = e.target.value;
    setSelectedModule(modId);
    setModuleDetail(null);
    setDetailError('');

    if (!modId) return;

    setLoadingDetail(true);
    fetchModuleDetail(modId)
      .then(data => setModuleDetail(data))
      .catch(err => setDetailError(err.message))
      .finally(() => setLoadingDetail(false));
  }, []);

  // ---- Render ----
  return (
    <div className="app-shell">
      {/* ---- Header ---- */}
      <header className="app-header">
        <div className="header-icon" aria-hidden="true">⚡</div>
        <div>
          <div className="header-title">Module Discovery Dashboard</div>
        </div>
        <span className="header-subtitle">MQTT · FastAPI · React</span>
        <div
          className={`status-badge ${sites.length > 0 ? 'online' : 'offline'}`}
          aria-label="Backend connection status"
        >
          <span className="status-dot" />
          {sites.length > 0 ? 'Connected' : 'Disconnected'}
        </div>
      </header>

      {/* ---- Main ---- */}
      <main className="main-content">
        <h1 className="section-label">Live Module Explorer</h1>

        {/* ---- Errors ---- */}
        {siteError && (
          <div className="error-box" role="alert">
            ⚠ Could not reach backend: {siteError}
          </div>
        )}

        {/* ---- Control Panel ---- */}
        <div className="control-panel">

          {/* Site dropdown */}
          <div className="select-group">
            <label htmlFor="site-select" className="select-label">
              <span className="icon">🏭</span> Select Site
            </label>
            <select
              id="site-select"
              className="custom-select"
              value={selectedSite}
              onChange={handleSiteChange}
              disabled={loadingSites || sites.length === 0}
              aria-label="Select a site"
            >
              <option value="">
                {loadingSites ? 'Loading sites…' : '— Choose a site —'}
              </option>
              {sites.map(id => (
                <option key={id} value={id}>Site {id}</option>
              ))}
            </select>
          </div>

          {/* Module dropdown */}
          <div className="select-group">
            <label htmlFor="module-select" className="select-label">
              <span className="icon">📡</span> Select Module
              {modules.length > 0 && (
                <span className="module-count">{modules.length} active</span>
              )}
            </label>
            <select
              id="module-select"
              className="custom-select"
              value={selectedModule}
              onChange={handleModuleChange}
              disabled={!selectedSite || loadingModules || modules.length === 0}
              aria-label="Select a module"
            >
              <option value="">
                {!selectedSite
                  ? '— Pick a site first —'
                  : loadingModules
                  ? 'Loading modules…'
                  : modules.length === 0
                  ? 'No active modules'
                  : '— Choose a module —'}
              </option>
              {modules.map(m => (
                <option key={m.moduleId} value={m.moduleId}>
                  {m.moduleId}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* ---- Module error ---- */}
        {moduleError && (
          <div className="error-box" role="alert">⚠ {moduleError}</div>
        )}

        {/* ---- Detail error ---- */}
        {detailError && (
          <div className="error-box" role="alert">⚠ {detailError}</div>
        )}

        {/* ---- Module Detail Section ---- */}
        {loadingDetail && (
          <div className="spinner-wrap" aria-label="Loading module details">
            <div className="spinner" />
          </div>
        )}

        {!loadingDetail && moduleDetail && (
          <ModuleCard module={moduleDetail} />
        )}

        {/* ---- Empty / instruction state ---- */}
        {!loadingDetail && !moduleDetail && !detailError && (
          <div className="empty-state" aria-live="polite">
            <div className="empty-icon">
              {!selectedSite ? '🏭' : !selectedModule ? '📡' : '🔍'}
            </div>
            <div className="empty-title">
              {!selectedSite
                ? 'Select a site to begin'
                : !selectedModule
                ? 'Now choose an active module'
                : 'No details found'}
            </div>
            <div className="empty-desc">
              {!selectedSite
                ? 'Choose a site from the dropdown. Active sites are those with modules currently sending MQTT heartbeats.'
                : !selectedModule
                ? 'Pick a module from the list. Only modules that have sent heartbeats in this session are shown.'
                : 'This module could not be found in the master registry.'}
            </div>
          </div>
        )}
      </main>

      {/* ---- Footer ---- */}
      <footer className="app-footer">
        MQTT Module Discovery System · Python + FastAPI + paho-mqtt · React + Vite
      </footer>
    </div>
  );
}
