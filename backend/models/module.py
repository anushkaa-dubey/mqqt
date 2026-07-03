"""
models/module.py
----------------
Python equivalent of Module.java.
Represents a single active module discovered via MQTT heartbeat.
"""

import time
from dataclasses import dataclass, field


@dataclass
class Module:
    """Holds state for a single active module."""

    module_id: str
    site_id: int
    last_seen: float = field(default_factory=time.time)  # Unix timestamp (seconds)

    def update_last_seen(self) -> None:
        """Refresh the last-seen timestamp to now (mirrors updateLastSeen() in Java)."""
        self.last_seen = time.time()

    def to_dict(self) -> dict:
        """Serialise to a plain dict for JSON responses."""
        return {
            "moduleId": self.module_id,
            "siteId": self.site_id,
            "lastSeen": self.last_seen,
        }

    def __repr__(self) -> str:
        return (
            f"Module(moduleId='{self.module_id}', "
            f"siteId={self.site_id}, lastSeen={self.last_seen})"
        )
