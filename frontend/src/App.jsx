/**
 * src/App.jsx
 * -----------
 * Root application component — fully driven by MQTT discovery.
 *
 * Flow:
 *  1. On mount (and every POLL_INTERVAL ms), fetch /sites.
 *     Sites list is derived entirely from live MQTT heartbeats on the backend.
 *     A new topic like "sites/4" will make Site 4 appear automatically.
 *
 *  2. When a site is selected, fetch /modules?site={id} once immediately,
 *     then poll it on an interval so new modules appear without a page reload.
 *
 *  3. When the user selects a module, fetch full details from /module/{id}.
 *
 *  4. A manual "Refresh" button forces an immediate re-fetch of sites & modules.
 *
 *  5. Heartbeat timeout is enforced on the backend — dead modules disappear
 *     automatically from the UI on the next poll cycle.
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { fetchSites, fetchModules, fetchModuleDetail } from './api/client';
import ModuleCard from './components/ModuleCard';

/** How often (ms) the frontend re-polls the backend for fresh discovery data */
// const POLL_INTERVAL = 5_000; // 5 seconds

export default function App() {
  // ── State ──────────────────────────────────────────────────────────────────
  const [sites, setSites] = useState([]);           // site IDs
  const [siteDetails, setSiteDetails] = useState([]);           // { siteId, activeModules }
  const [selectedSite, setSelectedSite] = useState('');

  const [modules, setModules] = useState([]);
  const [selectedModule, setSelectedModule] = useState('');

  const [moduleDetail, setModuleDetail] = useState(null);

  const [loadingSites, setLoadingSites] = useState(true);
  const [loadingModules, setLoadingModules] = useState(false);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [refreshing, setRefreshing] = useState(false);   // manual refresh spinner

  const [siteError, setSiteError] = useState('');
  const [moduleError, setModuleError] = useState('');
  const [detailError, setDetailError] = useState('');

  const [lastRefreshed, setLastRefreshed] = useState(null);       // Date object

  // Keep current selectedSite in a ref so interval callbacks don't go stale
  const selectedSiteRef = useRef(selectedSite);
  useEffect(() => { selectedSiteRef.current = selectedSite; }, [selectedSite]);

  // ── Site fetcher (used by poll + manual refresh) ───────────────────────────
  const loadSites = useCallback(async (silent = false) => {
    if (!silent) setLoadingSites(true);
    setSiteError('');
    try {
      const data = await fetchSites();
      setSites(data.sites ?? []);
      setSiteDetails(data.siteDetails ?? []);
      setLastRefreshed(new Date());
    } catch (err) {
      setSiteError(err.message);
    } finally {
      if (!silent) setLoadingSites(false);
    }
  }, []);

  // ── Module fetcher (used by poll + site selection + manual refresh) ────────
  const loadModules = useCallback(async (siteId, silent = false) => {
    if (!siteId) return;
    if (!silent) setLoadingModules(true);
    setModuleError('');
    try {
      const data = await fetchModules(Number(siteId));
      setModules(data.modules ?? []);
    } catch (err) {
      setModuleError(err.message);
    } finally {
      if (!silent) setLoadingModules(false);
    }
  }, []);

  // ── 1. Mount: initial load + polling ──────────────────────────────────────
  useEffect(() => {
    loadSites(false);           // first load (show spinner)

    //   const sitesTimer = setInterval(() => {
    //     loadSites(true);         
    //   }, POLL_INTERVAL);

    //   return () => clearInterval(sitesTimer);
  }, [loadSites]);

  // ── 2. Module auto-poll whenever a site is selected ───────────────────────
  // useEffect(() => {
  //   if (!selectedSite) return;

  //   const modulesTimer = setInterval(() => {
  //     loadModules(selectedSiteRef.current, true); // silent background poll
  //   }, POLL_INTERVAL);

  //   return () => clearInterval(modulesTimer);
  // }, [selectedSite, loadModules]);

  // ── 3. Handle site dropdown change ────────────────────────────────────────
  const handleSiteChange = useCallback((e) => {
    const siteId = e.target.value;
    setSelectedSite(siteId);
    setModules([]);
    setSelectedModule('');
    setModuleDetail(null);
    setModuleError('');
    setDetailError('');

    if (!siteId) return;
    loadModules(siteId, false);
  }, [loadModules]);

  // ── 4. Handle module dropdown change ──────────────────────────────────────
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

  // ── 5. Manual refresh ─────────────────────────────────────────────────────
  const handleRefresh = useCallback(async () => {
    setRefreshing(true);
    await loadSites(false);
    if (selectedSiteRef.current) {
      await loadModules(selectedSiteRef.current, false);
    }
    setRefreshing(false);
  }, [loadSites, loadModules]);

  // ── Derive site badge detail for selected site ─────────────────────────────
  const selectedSiteDetail = siteDetails.find(s => String(s.siteId) === String(selectedSite));

  // ── Render ─────────────────────────────────────────────────────────────────
  return (
    <div className="app-shell">
      {/* ── Header ── */}
      <header className="app-header">
        <div className="header-icon" aria-hidden="true"></div>
        <div>
          <div className="header-title">Module Discovery Dashboard</div>
          <div className="header-subtitle">MQTT-driven discovery</div>
        </div>

        <div className="header-actions">
          {/* Last-refreshed timestamp */}
          {lastRefreshed && (
            <span className="last-refreshed" title="Last data sync">
              {lastRefreshed.toLocaleTimeString()}
            </span>
          )}

          {/* Manual refresh button */}
          <button
            id="refresh-btn"
            className={`refresh-btn ${refreshing ? 'spinning' : ''}`}
            onClick={handleRefresh}
            disabled={refreshing}
            aria-label="Refresh sites and modules"
            title="Re-fetch latest sites and modules"
          >
            <span className="refresh-icon">↻</span>
            {refreshing ? 'Refreshing…' : 'Refresh'}
          </button>

          {/* Connection status */}
          <div
            className={`status-badge ${sites.length > 0 ? 'online' : 'offline'}`}
            aria-label="Backend connection status"
          >
            <span className="status-dot" />
            {sites.length > 0 ? `${sites.length} site${sites.length !== 1 ? 's' : ''} live` : 'No sites'}
          </div>
        </div>
      </header>

      {/* ── Main ── */}
      <main className="main-content">
        <h1 className="section-label">Live Module Explorer</h1>

        {/* Discovery info banner */}
        <div className="discovery-banner" aria-live="polite">
          <span>
            Sites and modules are discovered automatically from live MQTT heartbeats.
            Click Refresh to fetch newly discovered sites and modules.
          </span>
        </div>

        {/* Errors */}
        {siteError && (
          <div className="error-box" role="alert">
            ⚠ Could not reach backend: {siteError}
          </div>
        )}

        {/* ── Control Panel ── */}
        <div className="control-panel">

          {/* Site dropdown */}
          <div className="select-group">
            <label htmlFor="site-select" className="select-label">
              <span className="icon"></span> Select Site
              {sites.length > 0 && (
                <span className="module-count">{sites.length} discovered</span>
              )}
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
                {loadingSites ? 'Discovering sites…' : sites.length === 0 ? 'No active sites' : '— Choose a site —'}
              </option>
              {siteDetails.length > 0
                ? siteDetails.map(s => (
                  <option key={s.siteId} value={s.siteId}>
                    Site {s.siteId} ({s.activeModules} module{s.activeModules !== 1 ? 's' : ''})
                  </option>
                ))
                : sites.map(id => (
                  <option key={id} value={id}>Site {id}</option>
                ))
              }
            </select>
          </div>

          {/* Module dropdown */}
          <div className="select-group">
            <label htmlFor="module-select" className="select-label">
              <span className="icon"></span> Select Module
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
                  {m.name && m.name !== m.moduleId
                    ? `${m.name} (${m.moduleId})`
                    : m.moduleId}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Poll status strip */}
        {selectedSite && (
          <div className="poll-strip" aria-live="polite">
            <span className="poll-dot" />
            Showing latest manually refreshed data
            {selectedSiteDetail
              ? `${selectedSiteDetail.activeModules} active module${selectedSiteDetail.activeModules !== 1 ? 's' : ''} on Site ${selectedSite}`
              : `Site ${selectedSite}`}
          </div>
        )}

        {moduleError && (
          <div className="error-box" role="alert">⚠ {moduleError}</div>
        )}

        {detailError && (
          <div className="error-box" role="alert">⚠ {detailError}</div>
        )}

        {loadingDetail && (
          <div className="spinner-wrap" aria-label="Loading module details">
            <div className="spinner" />
          </div>
        )}

        {!loadingDetail && moduleDetail && (
          <ModuleCard module={moduleDetail} />
        )}

        {!loadingDetail && !moduleDetail && !detailError && (
          <div className="empty-state" aria-live="polite">
            <div className="empty-title">
              {!selectedSite
                ? 'Select a site to begin'
                : !selectedModule
                  ? 'Now choose an active module'
                  : 'No details found'}
            </div>
            <div className="empty-desc">
              {!selectedSite
                ? 'Sites are discovered automatically from live MQTT heartbeats. Active sites appear in the dropdown above.'
                : !selectedModule
                  ? 'Pick a module from the list. Only modules with active heartbeats are shown. The list refreshes every 5 s.'
                  : 'This module could not be found in the registry.'}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
