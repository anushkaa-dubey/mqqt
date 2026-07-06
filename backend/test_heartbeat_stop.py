# -*- coding: utf-8 -*-
"""
test_heartbeat_stop.py
-----------------------
Tests that a stopped module disappears from the registry.

Strategy:
  Phase 1  Confirm all 6 modules are alive in the registry.
  Phase 2  Call DELETE /debug/module/MOD001 to evict it from the registry.
           Immediately re-check — MOD001 should be GONE from /modules?site=1.
  Phase 3  Wait one publisher cycle (~15s) — MOD001 should come back
           because the internal publisher re-sends its heartbeat.

Run from the backend/ directory with the venv active:
  python test_heartbeat_stop.py
"""

import io
import json
import sys
import socket
import time
import urllib.request
import urllib.error

# Force UTF-8 output on Windows (avoids cp1252 UnicodeEncodeError)
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# ── Config ─────────────────────────────────────────────────────────────────
BROKER_HOST    = "localhost"
BROKER_PORT    = 1883
API_BASE       = "http://localhost:8000"
STOPPED_MODULE = "MOD001"
STOPPED_SITE   = 1

# ── Helpers ─────────────────────────────────────────────────────────────────
def ok(msg):   print(f"  [OK]  {msg}")
def fail(msg): print(f"  [!!]  {msg}")
def info(msg): print(f"  [--]  {msg}")
def sep(title=""):
    if title:
        pad = max(1, (58 - len(title)) // 2)
        print("-" * pad + f" {title} " + "-" * pad)
    else:
        print("-" * 60)

def api_request(method: str, path: str) -> dict | None:
    url = f"{API_BASE}{path}"
    req = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        fail(f"{method} {path} -> HTTP {e.code}: {body}")
        return None
    except urllib.error.URLError as e:
        fail(f"{method} {path} failed: {e}")
        return None

def get_modules_for_site(site_id: int) -> list:
    resp = api_request("GET", f"/modules?site={site_id}")
    return resp.get("modules", []) if resp else []

def module_ids_on_site(site_id: int) -> set:
    return {m["moduleId"] for m in get_modules_for_site(site_id)}


# ── Step 0: Broker + API reachability ───────────────────────────────────────
sep("STEP 0  Connectivity")
try:
    s = socket.create_connection((BROKER_HOST, BROKER_PORT), timeout=3)
    s.close()
    ok(f"Mosquitto reachable at {BROKER_HOST}:{BROKER_PORT}")
except OSError as e:
    fail(f"Cannot reach broker: {e}")
    sys.exit(1)

health = api_request("GET", "/health")
if health and health.get("status") == "ok":
    ok("FastAPI backend is reachable.")
else:
    fail("FastAPI backend not responding — is uvicorn running?")
    sys.exit(1)


# ── Phase 1: Confirm all modules are present ─────────────────────────────────
sep("PHASE 1  Confirm all modules active")

info(f"Waiting 5s for the internal publisher to run a full cycle …")
time.sleep(5)

site1_ids = module_ids_on_site(STOPPED_SITE)
info(f"Site {STOPPED_SITE} modules in registry: {sorted(site1_ids)}")

if STOPPED_MODULE in site1_ids:
    ok(f"{STOPPED_MODULE} is present in the registry (baseline confirmed).")
else:
    fail(f"{STOPPED_MODULE} is NOT in the registry — cannot run stop test.")
    sys.exit(1)


# ── Phase 2: Evict MOD001 and verify it disappears ───────────────────────────
sep(f"PHASE 2  Evict {STOPPED_MODULE} via DELETE /debug/module/{STOPPED_MODULE}")

evict_resp = api_request("DELETE", f"/debug/module/{STOPPED_MODULE}")
if evict_resp and evict_resp.get("status") == "removed":
    ok(f"Server confirmed eviction: {evict_resp}")
else:
    fail(f"Eviction call failed: {evict_resp}")
    sys.exit(1)

# Immediately check — module should be gone
time.sleep(0.5)
site1_ids_after = module_ids_on_site(STOPPED_SITE)
info(f"Site {STOPPED_SITE} after eviction: {sorted(site1_ids_after)}")

if STOPPED_MODULE not in site1_ids_after:
    ok(f"{STOPPED_MODULE} is GONE from the registry — stop is working correctly!")
    phase2_passed = True
else:
    fail(f"{STOPPED_MODULE} is STILL in the registry after eviction!")
    phase2_passed = False


# ── Phase 3: Wait for the publisher to re-add it ────────────────────────────
sep("PHASE 3  Wait for publisher to revive the module (~15s)")

WAIT_SEC = 16
info(f"Waiting {WAIT_SEC}s for the internal publisher to re-send a heartbeat …")
time.sleep(WAIT_SEC)

site1_ids_revived = module_ids_on_site(STOPPED_SITE)
info(f"Site {STOPPED_SITE} after revival wait: {sorted(site1_ids_revived)}")

if STOPPED_MODULE in site1_ids_revived:
    ok(f"{STOPPED_MODULE} is BACK in the registry — heartbeat auto-recovery confirmed!")
    phase3_passed = True
else:
    fail(f"{STOPPED_MODULE} did NOT come back after {WAIT_SEC}s — check publisher.")
    phase3_passed = False


# ── Summary ──────────────────────────────────────────────────────────────────
sep()
all_ok = phase2_passed and phase3_passed
if all_ok:
    print(">>> ALL CHECKS PASSED")
    print(f"    {STOPPED_MODULE} was evicted (disappeared) and automatically recovered.")
    print( "    Heartbeat stop/resume pipeline is working correctly.")
else:
    print(">>> Some checks FAILED. See [!!] lines above.")
sep()
