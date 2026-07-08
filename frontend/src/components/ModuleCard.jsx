/**
 * src/components/ModuleCard.jsx
 * ------------------------------
 * Displays full details for a single module.
 * Data comes from GET /module/{moduleId} which merges live MQTT data
 * with static master-dictionary entries.
 */

import React from 'react';

// Keys that warrant monospace styling (IDs, versions, serial numbers)
const MONO_KEYS = new Set([
  'moduleId', 'serialNumber', 'firmwareVersion', 'hardwareVersion', 'lastSeen',
]);

// Human-readable labels for every possible key from the API response
const KEY_LABELS = {
  moduleId:        'Module ID',
  name:            'Name',
  serialNumber:    'Serial Number',
  firmwareVersion: 'Firmware Version',
  hardwareVersion: 'Hardware Version',
  manufacturer:    'Manufacturer',
  description:     'Description',
  location:        'Location',
  installDate:     'Install Date',
  warrantyExpiry:  'Warranty Expiry',
  siteId:          'Site ID',
  lastSeen:        'Last Seen',
  temperature:     'Temperature (°C)',
  humidity:        'Humidity (%)',
  battery:         'Battery (%)',
  signalStrength:  'Signal Strength (dBm)',
  deviceTimestamp: 'Device Timestamp',
};

// Keys to skip (already shown in the card header)
const SKIP_KEYS = new Set(['moduleId', 'name']);

/**
 * Format a Unix timestamp (seconds) into a readable string.
 * Returns "—" if null.
 */
function formatLastSeen(ts) {
  if (ts == null) return null;
  const date = new Date(ts * 1000);
  return date.toLocaleString();
}

export default function ModuleCard({ module }) {
  if (!module) return null;

  // Entries to render in the detail grid (skip header keys, maintain order)
  const entries = Object.entries(KEY_LABELS).filter(
    ([key]) => !SKIP_KEYS.has(key) && key in module
  );

  return (
    <div className="module-card" role="region" aria-label="Module details">
      {/* ---- Card Header ---- */}
      <div className="card-header">
        <div>
          <div className="card-module-id">{module.moduleId}</div>
          <div className="card-module-name">{module.name}</div>
        </div>
        {module.lastSeen && (
          <span className="lastseen-chip" title="Last heartbeat received">
            ● Active · {formatLastSeen(module.lastSeen)}
          </span>
        )}
      </div>

      {/* ---- Card Body ---- */}
      <div className="card-body">
        <div className="section-label">Module Details</div>
        <div className="detail-grid" style={{ marginTop: '14px' }}>
          {entries.map(([key, label]) => {
            const raw = module[key];
            const value = key === 'lastSeen' ? formatLastSeen(raw) : raw;
            const isEmpty = value == null || value === '';

            return (
              <div
                key={key}
                className={`detail-item ${key === 'description' ? 'desc-field' : ''}`}
              >
                <div className="detail-key">{label}</div>
                <div
                  className={
                    'detail-value' +
                    (isEmpty ? ' null' : MONO_KEYS.has(key) ? ' mono' : '')
                  }
                >
                  {isEmpty ? '—' : String(value)}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
