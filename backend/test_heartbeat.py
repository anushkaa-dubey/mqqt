# -*- coding: utf-8 -*-
"""
test_heartbeat.py
-----------------
End-to-end heartbeat test.

Steps:
  1. Verify Mosquitto broker is reachable on localhost:1883.
  2. Publish one heartbeat per module/site pair (same payload as mqtt_publisher.py).
  3. Wait a moment for the listener to process.
  4. Hit GET /sites and GET /modules?site={n} to confirm the registry updated.

Run from the backend/ directory with the venv active:
  python test_heartbeat.py
"""

import io
import json
import sys
import socket
import time

# Force UTF-8 output on Windows (avoids cp1252 UnicodeEncodeError)
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import paho.mqtt.client as mqtt
import urllib.request
import urllib.error

# ── Config ────────────────────────────────────────────────────────────────────
BROKER_HOST = "localhost"
BROKER_PORT  = 1883
API_BASE     = "http://localhost:8000"

PUBLISH_SCHEDULE = [
    ("sites/1", "MOD001"),
    ("sites/1", "MOD002"),
    ("sites/2", "MOD101"),
    ("sites/2", "MOD102"),
    ("sites/3", "MOD201"),
    ("sites/3", "MOD202"),
]

WAIT_AFTER_PUBLISH_SEC = 3   # give the listener time to update the registry

# ── Helpers ───────────────────────────────────────────────────────────────────
def ok(msg):  print(f"  ✅  {msg}")
def err(msg): print(f"  ❌  {msg}")
def info(msg):print(f"  ℹ   {msg}")
def sep():    print("-" * 60)

def api_get(path: str) -> dict | None:
    url = f"{API_BASE}{path}"
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return json.loads(r.read())
    except urllib.error.URLError as e:
        err(f"GET {path} failed: {e}")
        return None


# ── Step 1: Broker reachability ───────────────────────────────────────────────
sep()
print("STEP 1 — Broker reachability (TCP ping)")
sep()
try:
    s = socket.create_connection((BROKER_HOST, BROKER_PORT), timeout=3)
    s.close()
    ok(f"Mosquitto is reachable at {BROKER_HOST}:{BROKER_PORT}")
except OSError as e:
    err(f"Cannot reach broker: {e}")
    sys.exit(1)


# ── Step 2: Publish heartbeats ─────────────────────────────────────────────────
sep()
print("STEP 2 — Publishing heartbeats via MQTT")
sep()

pub_client = mqtt.Client(client_id="heartbeat-tester")
connected  = {"flag": False}

def on_connect(client, userdata, flags, rc):
    connected["flag"] = (rc == 0)

pub_client.on_connect = on_connect
pub_client.connect(BROKER_HOST, BROKER_PORT, keepalive=10)
pub_client.loop_start()

# Wait for connect
deadline = time.time() + 5
while not connected["flag"] and time.time() < deadline:
    time.sleep(0.1)

if not connected["flag"]:
    err("Could not connect to broker (timeout). Is Mosquitto running?")
    sys.exit(1)

ok("Test client connected to broker.")

import random

for topic, module_id in PUBLISH_SCHEDULE:
    payload = json.dumps({
        "moduleId":      module_id,
        "temperature":   round(random.uniform(18.0, 35.0), 1),
        "humidity":      round(random.uniform(30.0, 80.0), 1),
        "battery":       round(random.uniform(20.0, 100.0), 1),
        "signalStrength": random.randint(-90, -40),
        "timestamp":     time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    })
    result  = pub_client.publish(topic, payload, qos=1)
    result.wait_for_publish(timeout=3)
    ok(f"Published  topic={topic:<10}  payload={payload}")
    time.sleep(0.3)

pub_client.loop_stop()
pub_client.disconnect()

info(f"Waiting {WAIT_AFTER_PUBLISH_SEC}s for the listener to process messages …")
time.sleep(WAIT_AFTER_PUBLISH_SEC)


# ── Step 3: Verify REST API ────────────────────────────────────────────────────
sep()
print("STEP 3 — Verifying REST API")
sep()

# 3a. GET /sites
sites_resp = api_get("/sites")
if sites_resp is None:
    err("FastAPI server not responding — is uvicorn running?")
    sys.exit(1)

sites = sites_resp.get("sites", [])
info(f"GET /sites → {sites}")
if sites:
    ok(f"Registry has {len(sites)} active site(s): {sites}")
else:
    err("No active sites in registry — heartbeats may not have reached the listener.")

# 3b. GET /modules?site={n} for each site
all_passed = True
for site_id in sites:
    modules_resp = api_get(f"/modules?site={site_id}")
    if modules_resp is None:
        all_passed = False
        continue

    modules = modules_resp.get("modules", [])
    info(f"GET /modules?site={site_id} → {len(modules)} module(s)")
    for m in modules:
        mod_id   = m.get("moduleId", "?")
        name     = m.get("name", "<no name>")
        last_seen = m.get("lastSeen")
        age      = round(time.time() - last_seen, 1) if last_seen else "?"
        ok(f"  {name} ({mod_id})  — last seen {age}s ago")

    if not modules:
        err(f"Site {site_id}: no active modules found.")
        all_passed = False

sep()
if all_passed and sites:
    print("🎉  ALL CHECKS PASSED — heartbeat pipeline is working end-to-end.")
else:
    print("⚠   Some checks failed. See ❌ lines above.")
sep()
