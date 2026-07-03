/**
 * src/api/client.js
 * ------------------
 * Centralised API client.
 * All fetch calls to the FastAPI backend go through here so the base URL
 * is defined in one place.
 */

const BASE_URL = import.meta.env.VITE_API_URL ?? '';
// When running through the Vite dev-proxy, BASE_URL is '' and
// the proxy config in vite.config.js forwards the requests to :8000.

/**
 * fetchSites()
 * GET /sites -> { sites: [1, 2, 3] }
 */
export async function fetchSites() {
  const res = await fetch(`${BASE_URL}/sites`);
  if (!res.ok) throw new Error(`Failed to fetch sites (${res.status})`);
  return res.json(); // { sites: number[] }
}

/**
 * fetchModules(siteId)
 * GET /modules?site={siteId} -> { siteId, modules: [...] }
 */
export async function fetchModules(siteId) {
  const res = await fetch(`${BASE_URL}/modules?site=${siteId}`);
  if (!res.ok) throw new Error(`Failed to fetch modules for site ${siteId} (${res.status})`);
  return res.json(); // { siteId, modules: Module[] }
}

/**
 * fetchModuleDetail(moduleId)
 * GET /module/{moduleId} -> merged master + live data
 */
export async function fetchModuleDetail(moduleId) {
  const res = await fetch(`${BASE_URL}/module/${moduleId}`);
  if (!res.ok) throw new Error(`Failed to fetch module ${moduleId} (${res.status})`);
  return res.json();
}
