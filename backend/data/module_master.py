"""
data/module_master.py
----------------------
In-memory Module Master dictionary.

Every moduleId that the publisher can ever emit is listed here with
rich static metadata.  MQTT heartbeats only carry the moduleId; all
other fields are looked up from this dictionary at query time.

This is the single source of truth for module details — no database
needed for this demo.
"""

# ---------------------------------------------------------------------------
# Type alias for clarity
# ---------------------------------------------------------------------------
ModuleMasterEntry = dict  # { field: value }

# ---------------------------------------------------------------------------
# Master dictionary  { moduleId -> metadata }
# ---------------------------------------------------------------------------
MODULE_MASTER: dict[str, ModuleMasterEntry] = {
    # ---- Site 1 ----
    "MOD001": {
        "moduleId":         "MOD001",
        "name":             "Alpha Sensor Node",
        "serialNumber":     "SN-2024-001",
        "firmwareVersion":  "v3.1.4",
        "hardwareVersion":  "HW-Rev-B",
        "manufacturer":     "FacTech Industries",
        "description":      "Primary environmental monitoring node for Site 1. "
                            "Measures temperature, humidity, and CO₂ levels.",
        "location":         "Site 1 — Zone A",
        "installDate":      "2024-01-15",
        "warrantyExpiry":   "2027-01-15",
    },
    "MOD002": {
        "moduleId":         "MOD002",
        "name":             "Beta Sensor Node",
        "serialNumber":     "SN-2024-002",
        "firmwareVersion":  "v3.1.4",
        "hardwareVersion":  "HW-Rev-B",
        "manufacturer":     "FacTech Industries",
        "description":      "Secondary environmental monitoring node for Site 1. "
                            "Measures vibration and noise levels.",
        "location":         "Site 1 — Zone B",
        "installDate":      "2024-01-20",
        "warrantyExpiry":   "2027-01-20",
    },

    # ---- Site 2 ----
    "MOD101": {
        "moduleId":         "MOD101",
        "name":             "Gamma Control Unit",
        "serialNumber":     "SN-2024-101",
        "firmwareVersion":  "v4.0.2",
        "hardwareVersion":  "HW-Rev-C",
        "manufacturer":     "IndustraSense GmbH",
        "description":      "Edge controller for Site 2, handling PLC integration "
                            "and relay control for HVAC systems.",
        "location":         "Site 2 — Control Room",
        "installDate":      "2024-03-10",
        "warrantyExpiry":   "2027-03-10",
    },
    "MOD102": {
        "moduleId":         "MOD102",
        "name":             "Delta Power Monitor",
        "serialNumber":     "SN-2024-102",
        "firmwareVersion":  "v2.8.0",
        "hardwareVersion":  "HW-Rev-A",
        "manufacturer":     "IndustraSense GmbH",
        "description":      "Real-time power quality analyser for Site 2. "
                            "Tracks voltage, current, and power-factor.",
        "location":         "Site 2 — Electrical Panel",
        "installDate":      "2024-03-15",
        "warrantyExpiry":   "2027-03-15",
    },

    # ---- Site 3 ----
    "MOD201": {
        "moduleId":         "MOD201",
        "name":             "Epsilon Gateway",
        "serialNumber":     "SN-2024-201",
        "firmwareVersion":  "v5.2.1",
        "hardwareVersion":  "HW-Rev-D",
        "manufacturer":     "NexNode Systems",
        "description":      "IoT gateway for Site 3. Aggregates data from "
                            "downstream sensors and pushes to the cloud.",
        "location":         "Site 3 — Server Room",
        "installDate":      "2024-06-01",
        "warrantyExpiry":   "2027-06-01",
    },
    "MOD202": {
        "moduleId":         "MOD202",
        "name":             "Zeta Safety Controller",
        "serialNumber":     "SN-2024-202",
        "firmwareVersion":  "v1.9.7",
        "hardwareVersion":  "HW-Rev-B",
        "manufacturer":     "NexNode Systems",
        "description":      "Safety-rated controller for Site 3. Monitors "
                            "emergency-stop circuits and fire-suppression triggers.",
        "location":         "Site 3 — Safety Cabinet",
        "installDate":      "2024-06-05",
        "warrantyExpiry":   "2027-06-05",
    },
}


def get_module_details(module_id: str) -> ModuleMasterEntry | None:
    """Return the master record for a moduleId, or None if unknown."""
    return MODULE_MASTER.get(module_id)
