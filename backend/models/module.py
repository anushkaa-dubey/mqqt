"""
models/module.py
----------------
Python equivalent of Module.java.
Represents a single active module discovered via MQTT heartbeat.
"""

import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Module:
    """Holds state for a single active module."""

    module_id: str
    site_id: int
    last_seen: float = field(default_factory=time.time)  # Unix timestamp (seconds)

    # ── New telemetry fields from MQTT payload ────────────────────────────
    temperature: Optional[float] = None     # °C
    humidity: Optional[float] = None        # %RH
    battery: Optional[float] = None         # % (0-100)
    signal_strength: Optional[int] = None   # dBm (typically -120 .. 0)
    device_timestamp: Optional[str] = None  # ISO-8601 string from device

    def update_last_seen(
        self,
        temperature: Optional[float] = None,
        humidity: Optional[float] = None,
        battery: Optional[float] = None,
        signal_strength: Optional[int] = None,
        device_timestamp: Optional[str] = None,
    ) -> None:
        """Refresh the last-seen timestamp and optional telemetry fields."""
        self.last_seen = time.time()
        if temperature is not None:
            self.temperature = temperature
        if humidity is not None:
            self.humidity = humidity
        if battery is not None:
            self.battery = battery
        if signal_strength is not None:
            self.signal_strength = signal_strength
        if device_timestamp is not None:
            self.device_timestamp = device_timestamp

    def to_dict(self) -> dict:
        """Serialise to a plain dict for JSON responses."""
        return {
            "moduleId":        self.module_id,
            "siteId":          self.site_id,
            "lastSeen":        self.last_seen,
            "temperature":     self.temperature,
            "humidity":        self.humidity,
            "battery":         self.battery,
            "signalStrength":  self.signal_strength,
            "deviceTimestamp": self.device_timestamp,
        }

    def __repr__(self) -> str:
        return (
            f"Module(moduleId='{self.module_id}', "
            f"siteId={self.site_id}, lastSeen={self.last_seen}, "
            f"temp={self.temperature}, hum={self.humidity}, "
            f"bat={self.battery}, sig={self.signal_strength})"
        )
