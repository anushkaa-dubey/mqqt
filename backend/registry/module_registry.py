"""
registry/module_registry.py
----------------------------
Python equivalent of ModuleRegistry.java.
Thread-safe in-memory store of active modules.
Uses threading.Lock as a replacement for Java's ConcurrentHashMap.
"""

import threading
from typing import Dict, List

from models.module import Module


class ModuleRegistry:
    """
    Singleton-style registry that stores all modules that have sent
    a heartbeat via MQTT.  Thread-safe via an RLock so that FastAPI
    request handlers and the MQTT callback can both access it safely.
    """

    def __init__(self) -> None:
        # { moduleId -> Module } — mirrors ConcurrentHashMap<String, Module>
        self._active_modules: Dict[str, Module] = {}
        self._lock = threading.RLock()

    # ------------------------------------------------------------------
    # Mutators
    # ------------------------------------------------------------------

    def update_module(
        self,
        module_id: str,
        site_id: int,
        temperature: float | None = None,
        humidity: float | None = None,
        battery: float | None = None,
        signal_strength: int | None = None,
        device_timestamp: str | None = None,
    ) -> None:
        """
        Insert a new module or refresh the lastSeen timestamp on an
        existing one.  Mirrors the compute() lambda in ModuleRegistry.java.
        New telemetry fields are stored if provided.
        """
        with self._lock:
            if module_id not in self._active_modules:
                print(f"[Registry] New Module Connected : {module_id}")
                self._active_modules[module_id] = Module(
                    module_id,
                    site_id,
                    temperature=temperature,
                    humidity=humidity,
                    battery=battery,
                    signal_strength=signal_strength,
                    device_timestamp=device_timestamp,
                )
            else:
                self._active_modules[module_id].update_last_seen(
                    temperature=temperature,
                    humidity=humidity,
                    battery=battery,
                    signal_strength=signal_strength,
                    device_timestamp=device_timestamp,
                )
                print(f"[Registry] Heartbeat Received   : {module_id}")

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def remove_module(self, module_id: str) -> bool:
        """
        Remove a module from the registry (e.g., for testing or manual eviction).
        Returns True if the module existed and was removed, False if it wasn't present.
        """
        with self._lock:
            if module_id in self._active_modules:
                del self._active_modules[module_id]
                print(f"[Registry] Module Evicted       : {module_id}")
                return True
            return False

    def get_active_modules(self) -> List[Module]:
        """Return a snapshot of all active modules."""
        with self._lock:
            return list(self._active_modules.values())

    def get_modules_by_site(self, site_id: int) -> List[Module]:
        """Return active modules filtered to a specific siteId."""
        with self._lock:
            return [m for m in self._active_modules.values() if m.site_id == site_id]

    def get_module(self, module_id: str) -> Module | None:
        """Return a single module by its ID, or None if not found."""
        with self._lock:
            return self._active_modules.get(module_id)

    def get_all_site_ids(self) -> List[int]:
        """Return a sorted, deduplicated list of all siteIds seen so far."""
        with self._lock:
            return sorted({m.site_id for m in self._active_modules.values()})

    # ------------------------------------------------------------------
    # Debug helper
    # ------------------------------------------------------------------

    def print_modules(self) -> None:
        """Mirrors printModules() from Java — prints current registry state."""
        with self._lock:
            print("\n------ Active Modules ------")
            for mod in self._active_modules.values():
                print(mod)
            print("----------------------------\n")
