"""
mqtt/mqtt_listener.py
----------------------
Python equivalent of MqttListener.java.

Subscribes to "sites/#" on Mosquitto, parses the JSON payload, and
updates the ModuleRegistry — exactly mirroring the Java callback lambda.
"""

import json
import uuid

import paho.mqtt.client as mqtt

from registry.module_registry import ModuleRegistry

# Broker connection — mirrors "tcp://localhost:1883" in Java
BROKER_HOST = "localhost"
BROKER_PORT = 1883

# Wildcard topic — mirrors client.subscribe("sites/#") in Java
SUBSCRIBE_TOPIC = "sites/#"


class MqttListener:
    """
    Wraps a paho MQTT client, subscribes to SUBSCRIBE_TOPIC, and feeds
    incoming messages into the shared ModuleRegistry.
    """

    def __init__(self, registry: ModuleRegistry) -> None:
        self._registry = registry
        self._client = mqtt.Client(client_id=f"listener-{uuid.uuid4().hex[:8]}")

        # Bind callbacks
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

    # ------------------------------------------------------------------
    # MQTT callbacks
    # ------------------------------------------------------------------

    def _on_connect(self, client, userdata, flags, rc) -> None:  # noqa: ARG002
        if rc == 0:
            print("[Listener] Connected to Mosquitto broker.")
            # Subscribe inside on_connect so re-connections re-subscribe automatically
            client.subscribe(SUBSCRIBE_TOPIC, qos=1)
            print(f"[Listener] Subscribed to : {SUBSCRIBE_TOPIC}")
        else:
            print(f"[Listener] Connection failed with rc={rc}")

    def _on_message(self, client, userdata, message) -> None:  # noqa: ARG002
        """
        Mirrors the lambda passed to client.subscribe() in MqttListener.java.
        Parses JSON -> Payload, extracts siteId from topic, updates registry.
        New telemetry fields (temperature, humidity, battery, signalStrength,
        timestamp) are optional — payloads without them still work fine.
        """
        topic = message.topic
        raw = message.payload.decode("utf-8")

        print(f"\n[Listener] Message Received")
        print(f"[Listener] Topic   : {topic}")
        print(f"[Listener] Payload : {raw}")

        try:
            # JSON -> dict (equivalent to mapper.readValue(json, Payload.class))
            payload = json.loads(raw)
            module_id: str = payload["moduleId"]

            # Extract siteId from topic ("sites/1" -> 1)
            # Mirrors: int siteId = Integer.parseInt(topic.split("/")[1]);
            site_id: int = int(topic.split("/")[1])

            # ── Extract new optional telemetry fields ──────────────────────
            temperature:      float | None = payload.get("temperature")
            humidity:         float | None = payload.get("humidity")
            battery:          float | None = payload.get("battery")
            signal_strength:  int   | None = payload.get("signalStrength")
            device_timestamp: str   | None = payload.get("timestamp")

            # Update registry
            self._registry.update_module(
                module_id,
                site_id,
                temperature=temperature,
                humidity=humidity,
                battery=battery,
                signal_strength=signal_strength,
                device_timestamp=device_timestamp,
            )

            # Print current registry state
            self._registry.print_modules()

        except (KeyError, ValueError, json.JSONDecodeError) as exc:
            print(f"[Listener] ERROR parsing message: {exc}")

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """
        Connect to the broker and start the non-blocking network loop.
        Mirrors new MqttListener(registry) in Main.java.
        """
        self._client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
        self._client.loop_start()  # Background thread — non-blocking

    def stop(self) -> None:
        """Gracefully disconnect."""
        self._client.loop_stop()
        self._client.disconnect()
        print("[Listener] Disconnected.")
