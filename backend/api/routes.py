"""
api/routes.py
--------------
FastAPI route definitions.

Endpoints:
  GET /sites              -> list of all site IDs that have active modules
  GET /modules?site={id}  -> active modules for a given site
  GET /module/{moduleId}  -> full module details (registry + master)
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
    active module in the registry.
    """
    site_ids = _registry.get_all_site_ids()
    return JSONResponse(content={"sites": site_ids})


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
      1. Live registry data  (lastSeen, siteId)
      2. Static master data  (serial number, firmware, manufacturer, …)

    Raises 404 if the module is not in the master dictionary (i.e. unknown
    device) or if it has never sent a heartbeat.
    """
    # Check master dictionary first
    master = get_module_details(module_id)
    if master is None:
        raise HTTPException(
            status_code=404,
            detail=f"Module '{module_id}' not found in master registry.",
        )

    # Merge with live registry data (may be None if not yet seen via MQTT)
    live = _registry.get_module(module_id)
    live_data = live.to_dict() if live else {"lastSeen": None, "siteId": None}

    merged = {**master, **live_data}  # Live data wins for overlapping keys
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
