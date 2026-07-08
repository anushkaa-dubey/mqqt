"""
api/routes.py
--------------
FastAPI route definitions.
Endpoints:
  GET /sites              -> list of all site IDs dynamically discovered via MQTT
  GET /modules?site={id}  -> active modules for a given site (fully dynamic)
  GET /module/{moduleId}  -> full module details (registry + optional master data)
"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from registry.module_registry import ModuleRegistry
from data.module_master import get_module_details, MODULE_MASTER

router = APIRouter()

# ---------------------------------------------------------------------------
# The registry is injected at app startup (set by main.py).
# Using a module-level variable is intentional — the registry is a singleton.
# ---------------------------------------------------------------------------
_registry: ModuleRegistry | None = None


def set_registry(registry: ModuleRegistry) -> None:
    """Called once at startup to inject the shared registry into this module."""
    global _registry
    _registry = registry


# ---------------------------------------------------------------------------
# GET /sites
# ---------------------------------------------------------------------------

@router.get("/sites", summary="List all sites with active modules")
def get_sites() -> JSONResponse:
    """
    Returns a list of all site IDs that currently have at least one
    active module in the registry.  The list is 100 % derived from
    live MQTT heartbeats 
    New MQTT topics (e.g. "sites/4") will appear here automatically
    the moment the first heartbeat arrives.
    """
    all_modules = _registry.get_active_modules()

    # Build per-site metadata from the live registry
    site_map: dict = {}
    for m in all_modules:
        sid = m.site_id
        if sid not in site_map:
            site_map[sid] = {"siteId": sid, "activeModules": 0}
        site_map[sid]["activeModules"] += 1

    # Sorted list of site objects
    sites_detail = sorted(site_map.values(), key=lambda s: s["siteId"])
    site_ids     = [s["siteId"] for s in sites_detail]

    return JSONResponse(content={
        "sites":      site_ids,       # kept for backward-compatibility
        "siteDetails": sites_detail,  # richer info for the UI
    })


# ---------------------------------------------------------------------------
# GET /modules?site={siteId}
# ---------------------------------------------------------------------------

@router.get("/modules", summary="List active modules for a site")
def get_modules(site: int = Query(..., description="Site ID to filter modules by")) -> JSONResponse:
    """
    Returns only the ACTIVE modules for the requested siteId.
    Each entry contains the moduleId and lastSeen timestamp from the
    live registry — extra details come from /module/{moduleId}.
    """
    modules = _registry.get_modules_by_site(site)

    if not modules:
        # Site exists in master but has no active heartbeats yet
        return JSONResponse(content={"siteId": site, "modules": []})

    def _enrich(m) -> dict:
        base = m.to_dict()
        master_entry = MODULE_MASTER.get(m.module_id, {})
        base["name"] = master_entry.get("name", m.module_id)  # fallback to ID
        return base

    return JSONResponse(content={
        "siteId": site,
        "modules": [_enrich(m) for m in modules],
    })


# ---------------------------------------------------------------------------
# GET /module/{moduleId}
# ---------------------------------------------------------------------------

@router.get("/module/{module_id}", summary="Get full details for a module")
def get_module(module_id: str) -> JSONResponse:
    """
    Returns complete module details by merging:
      1. Live registry data  (lastSeen, siteId, telemetry)  — always queried first
      2. Static master data  (serial number, firmware, …)   — optional enrichment

    If the module is not in MODULE_MASTER (i.e. dynamically discovered via MQTT),
    we still return the live telemetry data instead of a 404.  This enables
    fully dynamic modules to be viewed without any code changes.

    Raises 404 only if the module has never sent a heartbeat at all.
    """
    # Live data is the authoritative source — must exist
    live = _registry.get_module(module_id)
    if live is None:
        raise HTTPException(
            status_code=404,
            detail=f"Module '{module_id}' has no active heartbeat in the registry.",
        )

    live_data = live.to_dict()

    # Enrich with static master data if available (optional)
    master = get_module_details(module_id)
    if master:
        merged = {**master, **live_data}  # Live data wins for overlapping keys
    else:
        # Dynamically discovered module — no master entry, return live-only data
        merged = {
            **live_data,
            "name": module_id,   # Fallback display name
            "_discovered": True, # Flag to indicate no master record exists
        }

    return JSONResponse(content=merged)


# ---------------------------------------------------------------------------
# DELETE /debug/module/{moduleId}   ← TEST / DEBUG ONLY
# ---------------------------------------------------------------------------

@router.delete("/debug/module/{module_id}", summary="[Debug] Evict a module from the registry")
def debug_evict_module(module_id: str) -> JSONResponse:
    """
    Forcefully removes a module from the in-memory registry.
    Useful for testing heartbeat stop behaviour without waiting for TTL.

    The internal publisher will re-add the module on its next heartbeat cycle.
    """
    removed = _registry.remove_module(module_id)
    if not removed:
        raise HTTPException(
            status_code=404,
            detail=f"Module '{module_id}' not found in live registry.",
        )
    return JSONResponse(content={"evicted": module_id, "status": "removed"})
