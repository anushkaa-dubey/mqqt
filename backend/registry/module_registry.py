"""
registry/module_registry.py

Timeout-based eviction
-----------------------
Call start_cleanup(timeout_sec, check_interval_sec) once at startup to
launch a background daemon thread that periodically scans _active_modules
and evicts any entry whose lastSeen is older than timeout_sec seconds.

Call stop_cleanup() during shutdown to signal the thread to exit cleanly.
"""

import time
import threading
from typing import Dict, List, Optional

from models.module import Module


class ModuleRegistry:

    def __init__(self) -> None:
        # { moduleId -> Module } — mirrors ConcurrentHashMap<String, Module>
        self._active_modules: Dict[str, Module] = {}
        self._lock = threading.RLock()

        # Cleanup thread state
        self._stop_cleanup = threading.Event()
        self._cleanup_thread: Optional[threading.Thread] = None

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
    # Timeout-based auto-eviction
    # ------------------------------------------------------------------

    def start_cleanup(self, timeout_sec: float = 45.0, check_interval_sec: float = 10.0) -> None:
        if self._cleanup_thread and self._cleanup_thread.is_alive():
            print("[Registry] Cleanup thread is already running — skipping start.")
            return

        self._stop_cleanup.clear()

        def _cleanup_loop() -> None:
            print(
                f"[Registry] Cleanup thread started  "
                f"(timeout={timeout_sec}s, check every {check_interval_sec}s)"
            )
            while not self._stop_cleanup.wait(timeout=check_interval_sec):
                self._evict_stale(timeout_sec)
            print("[Registry] Cleanup thread stopped.")

        self._cleanup_thread = threading.Thread(
            target=_cleanup_loop,
            daemon=True,
            name="registry-cleanup",
        )
        self._cleanup_thread.start()

    def stop_cleanup(self) -> None:
        self._stop_cleanup.set()
        if self._cleanup_thread and self._cleanup_thread.is_alive():
            self._cleanup_thread.join(timeout=5)

    def _evict_stale(self, timeout_sec: float) -> None:
        now = time.time()
        stale: List[str] = []

        with self._lock:
            for module_id, module in self._active_modules.items():
                age = now - module.last_seen
                if age > timeout_sec:
                    stale.append(module_id)

            for module_id in stale:
                del self._active_modules[module_id]
                print(
                    f"[Registry] Module Timed Out     : {module_id}  "
                    f"(no heartbeat for >{timeout_sec:.0f}s)"
                )

        if stale:
            print(f"[Registry] Evicted {len(stale)} stale module(s): {stale}")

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
