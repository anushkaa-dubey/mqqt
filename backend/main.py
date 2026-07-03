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
from mqtt.mqtt_publisher import MqttPublisher
from api.routes import router, set_registry


# ---------------------------------------------------------------------------
# Lifespan — startup / shutdown hooks (replaces @app.on_event in modern FastAPI)
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: initialise the registry, MQTT listener, and MQTT publisher.
    Shutdown: stop MQTT clients gracefully.
    """
    # 1. Shared in-memory registry
    registry = ModuleRegistry()

    # 2. Inject registry into the route module
    set_registry(registry)

    # 3. Start MQTT listener (subscribes to sites/#)
    listener = MqttListener(registry)
    listener.start()

    # 4. Start dummy publisher
    publisher = MqttPublisher()
    publisher.start()

    print("[Main] MQTT listener and publisher are running.")
    print("[Main] FastAPI is ready.")

    yield  # Application runs here

    # Shutdown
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

# Allow React dev server (port 5173) to call the API without CORS errors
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
