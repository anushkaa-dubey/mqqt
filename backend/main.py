"""
main.py
--------
FastAPI application entry point.

This file is the Python equivalent of Main.java.  It:
  1. Creates the shared ModuleRegistry (mirrors: ModuleRegistry registry = new ModuleRegistry())
  2. Starts the MqttListener               (mirrors: new MqttListener(registry))
  3. Starts the MqttPublisher              (mirrors: MqttPublisher publisher = new MqttPublisher())
  4. Mounts the REST API routes
  5. Runs uvicorn

Run with:
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from registry.module_registry import ModuleRegistry
from mqtt.mqtt_listener import MqttListener
from mqtt.mqtt_publisher import MqttPublisher, HEARTBEAT_TIMEOUT_SEC
from api.routes import router, set_registry

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Shared in-memory registry
    registry = ModuleRegistry()

    # 2. Inject registry into the route module
    set_registry(registry)

    # 3. Start timeout-based cleanup thread
    #    Modules that miss heartbeats for HEARTBEAT_TIMEOUT_SEC are auto-evicted.
    #    check_interval_sec is set to ~1/4 of the timeout for responsive eviction.
    registry.start_cleanup(
        timeout_sec=HEARTBEAT_TIMEOUT_SEC,
        check_interval_sec=max(5.0, HEARTBEAT_TIMEOUT_SEC / 4),
    )

    # 4. Start MQTT listener (subscribes to sites/#)
    listener = MqttListener(registry)
    listener.start()

    # 5. Start dummy publisher 
    publisher = MqttPublisher()
    publisher.start()

    print(f"[Main] Registry cleanup active  (timeout={HEARTBEAT_TIMEOUT_SEC}s).")
    print("[Main] MQTT listener is running.")
    print("[Main] FastAPI is ready.")

    yield  # Application runs here

    # Shutdown
    registry.stop_cleanup()
    listener.stop()
    publisher.stop()
    print("[Main] Shutdown complete.")


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="MQTT Module Discovery API",
    description=(
        "FastAPI backend that listens to MQTT heartbeats from industrial "
        "modules and exposes them via REST API. Python port of the Java "
        "Spring Boot implementation."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routes
app.include_router(router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health", tags=["health"])
def health() -> dict:
    """Quick liveness probe."""
    return {"status": "ok"}
