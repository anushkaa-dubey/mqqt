"""
mqtt/mqtt_publisher.py
-----------------------
Python equivalent of MqttPublisher.java.

Connects to the Mosquitto broker and continuously publishes dummy
heartbeat payloads for 6 modules across 3 sites, identical to the
Java implementation.

Site 1 -> MOD001, MOD002  (topic: sites/1)
Site 2 -> MOD101, MOD102  (topic: sites/2)
Site 3 -> MOD201, MOD202  (topic: sites/3)
"""

import json
import time
import uuid
import threading
import random
from datetime import datetime

import paho.mqtt.client as mqtt

# Broker connection — mirrors "tcp://localhost:1883" in Java
BROKER_HOST = "localhost"
BROKER_PORT = 1883

# Dummy data that the publisher cycles through, mirroring publishDummyData()
PUBLISH_SCHEDULE = [
    ("sites/1", "MOD001"),
    ("sites/1", "MOD002"),
    ("sites/2", "MOD101"),
    ("sites/2", "MOD102"),
    ("sites/3", "MOD201"),
    ("sites/3", "MOD202"),
]

# Delay between individual publishes within one cycle (mirrors Thread.sleep(1000))
INTER_PUBLISH_DELAY_SEC = 1.0

# Delay between full publish cycles (mirrors Thread.sleep(5000) in Main.java)
CYCLE_DELAY_SEC = 5.0


class MqttPublisher:

    def __init__(self) -> None:
        self._client = mqtt.Client(client_id=f"publisher-{uuid.uuid4().hex[:8]}")
        self._client.on_connect = self._on_connect
        self._stop_event = threading.Event()

    # ------------------------------------------------------------------
    # Connection callbacks
    # ------------------------------------------------------------------

    def _on_connect(self, client, userdata, flags, rc) -> None:  # noqa: ARG002
        if rc == 0:
            print("[Publisher] Connected to Mosquitto broker.")
        else:
            print(f"[Publisher] Connection failed with rc={rc}")

    # ------------------------------------------------------------------
    # Publishing
    # ------------------------------------------------------------------

    def _publish(self, topic: str, module_id: str) -> None:
        """Publish a single JSON heartbeat. Mirrors the private publish() in Java."""
        # payload = json.dumps({"moduleId": module_id})
        payload = json.dumps({
            "moduleId":      module_id,
            "temperature":   round(random.uniform(24, 35), 1),
            "humidity":      random.randint(40, 80),
            "battery":       random.randint(70, 100),
            "signalStrength": random.randint(-80, -50),
            "timestamp":     datetime.utcnow().isoformat(),
        })
        self._client.publish(topic, payload, qos=1)
        print(f"[Publisher] Published -> Topic: {topic}  Payload: {payload}")

    def publish_dummy_data(self) -> None:
        """
        Publish one full cycle of dummy data.
        Mirrors publishDummyData() in MqttPublisher.java.
        """
        for topic, module_id in PUBLISH_SCHEDULE:
            if self._stop_event.is_set():
                break
            self._publish(topic, module_id)
            time.sleep(INTER_PUBLISH_DELAY_SEC)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """
        Connect to the broker and start the continuous publish loop
        in a daemon thread so it doesn't block FastAPI startup.
        Mirrors the while(true) loop in Main.java.
        """
        self._client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
        self._client.loop_start()  # Non-blocking network loop

        def _loop() -> None:
            print("[Publisher] Starting continuous publish loop …")
            while not self._stop_event.is_set():
                self.publish_dummy_data()
                # Wait between cycles but honour stop requests promptly
                self._stop_event.wait(timeout=CYCLE_DELAY_SEC)

        thread = threading.Thread(target=_loop, daemon=True, name="mqtt-publisher")
        thread.start()

    def stop(self) -> None:
        """Gracefully stop the publisher."""
        self._stop_event.set()
        self._client.loop_stop()
        self._client.disconnect()
        print("[Publisher] Disconnected.")
