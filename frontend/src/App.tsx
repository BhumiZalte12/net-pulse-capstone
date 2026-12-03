import { useEffect, useState, type FormEvent } from "react";

type DeviceStatus = "online" | "offline";
type DeviceType = "router" | "switch" | "server";
type Device = {
  device_id: string;
  name: string;
  device_type: DeviceType;
  ip_address: string;
  status: DeviceStatus;
};
type Summary = {
  total_devices: number;
  online_count: number;
  offline_count: number;
  device_types: DeviceType[];
};
type DeviceTypeAnalytics = {
  device_type: DeviceType;
  total_count: number;
  online_count: number;
  offline_count: number;
};
type LatestAlertAnalytics = {
  alert_id: number;
  device_id: string;
  device_name: string;
  message: string;
  timestamp: string;
};
type DeviceAlertAnalytics = {
  device_id: string;
  device_name: string;
  device_type: DeviceType;
  status: DeviceStatus;
  alert_count: number;
  latest_alert: LatestAlertAnalytics | null;
};
type DeviceAnalytics = {
  total_devices: number;
  online_devices: number;
  offline_devices: number;
  total_alerts: number;
  device_type_counts: DeviceTypeAnalytics[];
  device_alert_counts: DeviceAlertAnalytics[];
  repeated_alert_device_count: number;
  repeated_alert_devices: DeviceAlertAnalytics[];
  latest_alerts: LatestAlertAnalytics[];
};
type DevicePayload = Omit<Device, "device_id">;

const emptySummary: Summary = {
  total_devices: 0,
  online_count: 0,
  offline_count: 0,
  device_types: [],
};

async function readError(response: Response) {
  const body = await response.json().catch(() => null);
  if (typeof body?.detail === "string") return body.detail;
  if (Array.isArray(body?.detail)) {
    return body.detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join(" ");
  }
  return `Request failed (${response.status}).`;
}

function App() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [summary, setSummary] = useState<Summary>(emptySummary);
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("all");
  const [deviceType, setDeviceType] = useState("all");
  const [isLoading, setIsLoading] = useState(true);
  const [isAnalyticsLoading, setIsAnalyticsLoading] = useState(true);
  const [error, setError] = useState("");
  const [analyticsError, setAnalyticsError] = useState("");
  const [notice, setNotice] = useState("");
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setIsLoading(true);
      setError("");
      setIsAnalyticsLoading(true);
      setAnalyticsError("");
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (status !== "all") params.set("status", status);
      if (deviceType !== "all") params.set("device_type", deviceType);
      const query = params.size ? `?${params.toString()}` : "";
      try {
        const [deviceResponse, summaryResponse] = await Promise.all([
          fetch(`/api/devices${query}`, { signal: controller.signal }),
          fetch("/api/devices/summary", { signal: controller.signal }),
        ]);
        if (!deviceResponse.ok) throw new Error(await readError(deviceResponse));
        if (!summaryResponse.ok) throw new Error(await readError(summaryResponse));
        const [deviceData, summaryData] = await Promise.all([
          deviceResponse.json() as Promise<Device[]>,
          summaryResponse.json() as Promise<Summary>,
        ]);
        setDevices(deviceData);
        setSummary(summaryData);
        try {
          const analyticsResponse = await fetch("/api/analytics/devices", { signal: controller.signal });
          if (!analyticsResponse.ok) throw new Error(await readError(analyticsResponse));
          setAnalytics(await analyticsResponse.json() as DeviceAnalytics);
        } catch (analyticsRequestError) {
          if (analyticsRequestError instanceof Error && analyticsRequestError.name !== "AbortError") {
            setAnalyticsError(analyticsRequestError.message || "Could not load analytics.");
          }
        } finally {
          if (!controller.signal.aborted) setIsAnalyticsLoading(false);
        }
      } catch (requestError) {
        if (requestError instanceof Error && requestError.name !== "AbortError") {
          setError(requestError.message || "Could not reach the device service.");
          setAnalyticsError(requestError.message || "Could not load analytics.");
          setIsAnalyticsLoading(false);
        }
      } finally {
        if (!controller.signal.aborted) setIsLoading(false);
      }
    }, 180);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [search, status, deviceType, refreshKey]);

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError("");
    setIsSubmitting(true);
    const formData = new FormData(event.currentTarget);
    const payload: DevicePayload = {
      name: String(formData.get("name")).trim(),
      device_type: String(formData.get("device_type")) as DeviceType,
      ip_address: String(formData.get("ip_address")).trim(),
      status: "online",
    };
    try {
      const response = await fetch("/api/devices", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!response.ok) throw new Error(await readError(response));
      setIsFormOpen(false);
      setNotice(`${payload.name} was added to the inventory.`);
      setRefreshKey((key) => key + 1);
      window.setTimeout(() => setNotice(""), 4500);
    } catch (requestError) {
      setFormError(requestError instanceof Error ? requestError.message : "Registration failed.");
    } finally {
      setIsSubmitting(false);
    }
  }

  function clearFilters() {
    setSearch("");
    setStatus("all");
    setDeviceType("all");
  }

  const filtersActive = Boolean(search.trim()) || status !== "all" || deviceType !== "all";
  const chartMaximum = Math.max(
    1,
    ...(analytics?.device_type_counts.map((item) => item.total_count) ?? [0]),
  );

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#inventory" aria-label="NetPulse home">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <span>netpulse<span className="brand-period">.</span></span>
        </a>
        <div className="topbar-meta"><span className="live-dot" /> NETWORK OPERATIONS <span className="meta-divider">/</span> DEVICE INVENTORY</div>
        <div className="topbar-date">ADMIN CONSOLE</div>
      </header>

      <main id="inventory" className="workspace">
        <div className="page-heading">
          <div>
            <p className="eyebrow">FLEET OVERVIEW <span>·</span> LIVE INVENTORY</p>
            <h1>Devices</h1>
            <p className="page-subtitle">Track and manage the network, one device at a time.</p>
          </div>
          <button className="primary-button" onClick={() => { setFormError(""); setIsFormOpen(true); }}>
            <span className="plus-sign" aria-hidden="true">+</span> Add Device
          </button>
        </div>

        <section className="summary-grid" aria-label="Device summary">
          <article className="summary-tile total-tile">
            <div className="tile-topline"><span className="tile-label">TOTAL DEVICES</span><span className="tile-icon tile-icon-dark" aria-hidden="true">▤</span></div>
            <strong>{analytics?.total_devices ?? summary.total_devices}</strong>
            <span className="tile-footnote">registered in inventory</span>
          </article>
          <article className="summary-tile online-tile">
            <div className="tile-topline"><span className="tile-label">ONLINE</span><span className="tile-icon tile-icon-green" aria-hidden="true">↗</span></div>
            <strong>{analytics?.online_devices ?? summary.online_count}</strong>
            <span className="tile-footnote"><span className="status-dot online-dot" /> responding devices</span>
          </article>
          <article className="summary-tile offline-tile">
            <div className="tile-topline"><span className="tile-label">OFFLINE</span><span className="tile-icon tile-icon-coral" aria-hidden="true">!</span></div>
            <strong>{analytics?.offline_devices ?? summary.offline_count}</strong>
            <span className="tile-footnote"><span className="status-dot offline-dot" /> require attention</span>
          </article>
          <article className="summary-tile types-tile">
            <div className="tile-topline"><span className="tile-label">DEVICE TYPES</span><span className="tile-icon tile-icon-yellow" aria-hidden="true">⌘</span></div>
            <strong>{summary.device_types.length.toString().padStart(2, "0")}</strong>
            <span className="tile-footnote">router · switch · server</span>
          </article>
        </section>

        <div className="analytics-grid">
          <section className="analytics-panel" aria-labelledby="device-analytics-title">
            <div className="analytics-heading">
              <div><p className="eyebrow">FLEET HEALTH</p><h2 id="device-analytics-title">Device analytics</h2></div>
              <span className="analytics-kicker">BY TYPE / STATUS</span>
            </div>
            {isAnalyticsLoading ? <p className="analytics-state">Loading device analytics…</p>
              : analyticsError ? <p className="analytics-error" role="alert">{analyticsError}</p>
              : analytics ? <>
                <div className="bar-legend"><span><i className="legend-online" /> Online</span><span><i className="legend-offline" /> Offline</span></div>
                <div className="type-chart">
                  {analytics.device_type_counts.map((item) => (
                    <div className="type-chart-row" key={item.device_type}>
                      <div className="type-chart-label"><strong>{item.device_type}</strong><span>{item.total_count} {item.total_count === 1 ? "device" : "devices"}</span></div>
                      <div className="bar-track" role="img" aria-label={`${item.device_type}: ${item.online_count} online, ${item.offline_count} offline`}>
                        <span className="bar-online" style={{ width: `${(item.online_count / chartMaximum) * 100}%` }} />
                        <span className="bar-offline" style={{ width: `${(item.offline_count / chartMaximum) * 100}%` }} />
                      </div>
                      <span className="bar-count">{item.online_count}<b>/</b>{item.offline_count}</span>
                    </div>
                  ))}
                </div>
              </> : <p className="analytics-state">Device analytics are unavailable.</p>}
          </section>

          <section className="analytics-panel alert-analytics-panel" aria-labelledby="alert-analytics-title">
            <div className="analytics-heading">
              <div><p className="eyebrow">INCIDENT SIGNAL</p><h2 id="alert-analytics-title">Alert analytics</h2></div>
              <span className="analytics-kicker">EVENT HISTORY</span>
            </div>
            {isAnalyticsLoading ? <p className="analytics-state">Loading alert analytics…</p>
              : analyticsError ? <p className="analytics-error" role="alert">{analyticsError}</p>
              : analytics ? <>
                <div className="alert-metrics">
                  <div><span>Total alerts</span><strong>{analytics.total_alerts}</strong></div>
                  <div><span>Repeat devices</span><strong>{analytics.repeated_alert_device_count}</strong></div>
                </div>
                <div className="alert-subsection">
                  <h3>Repeated-alert devices</h3>
                  {analytics.repeated_alert_devices.length ? <div className="repeat-list">
                    {analytics.repeated_alert_devices.map((item) => (
                      <div className="repeat-row" key={item.device_id}>
                        <span className="repeat-symbol" aria-hidden="true">!</span>
                        <div className="repeat-device"><strong>{item.device_name}</strong><span>{item.device_type} · {item.status}</span></div>
                        <strong className="repeat-count">{item.alert_count}<small> alerts</small></strong>
                      </div>
                    ))}
                  </div> : <p className="analytics-state compact-state">No repeated-alert devices.</p>}
                </div>
                <div className="alert-subsection latest-subsection">
                  <h3>Latest alerts</h3>
                  {analytics.latest_alerts.length ? <div className="latest-alert-list">
                    {analytics.latest_alerts.map((alert) => (
                      <article className="latest-alert" key={alert.alert_id}>
                        <div className="latest-alert-top"><strong>{alert.device_name}</strong><time dateTime={alert.timestamp}>{new Date(alert.timestamp).toLocaleString()}</time></div>
                        <p>{alert.message}</p>
                      </article>
                    ))}
                  </div> : <p className="analytics-state compact-state">No alerts recorded yet.</p>}
                </div>
              </> : <p className="analytics-state">Alert analytics are unavailable.</p>}
          </section>
        </div>

        {notice && <div className="success-notice" role="status">{notice}</div>}

        <section className="inventory-section" aria-labelledby="inventory-title">
          <div className="inventory-heading">
            <div><h2 id="inventory-title">Device inventory</h2><p>Search and narrow your network view</p></div>
            <span className="record-count">{isLoading ? "Updating…" : `${devices.length} ${devices.length === 1 ? "record" : "records"}`}</span>
          </div>

          <div className="filter-bar">
            <label className="search-box">
              <span className="search-icon" aria-hidden="true">⌕</span>
              <span className="sr-only">Search device name or IP</span>
              <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search name or IP address" />
              {search && <button className="input-clear" type="button" aria-label="Clear search" onClick={() => setSearch("")}>×</button>}
            </label>
            <label className="select-wrap"><span>Status</span><select value={status} onChange={(event) => setStatus(event.target.value)}><option value="all">All statuses</option><option value="online">Online</option><option value="offline">Offline</option></select></label>
            <label className="select-wrap"><span>Type</span><select value={deviceType} onChange={(event) => setDeviceType(event.target.value)}><option value="all">All types</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
            <button className="clear-button" disabled={!filtersActive} onClick={clearFilters}>Clear filters</button>
          </div>

          {error && <div className="error-banner" role="alert"><strong>Could not load devices.</strong> {error} <button onClick={() => setRefreshKey((key) => key + 1)}>Retry</button></div>}
          <div className="table-frame">
            <table>
              <thead><tr><th>DEVICE</th><th>TYPE</th><th>IP ADDRESS</th><th>STATUS</th><th>DEVICE ID</th></tr></thead>
              <tbody>
                {devices.map((device) => (
                  <tr key={device.device_id}>
                    <td><div className="device-name"><span className={`device-glyph ${device.device_type}`} aria-hidden="true">{device.device_type === "router" ? "⌁" : device.device_type === "switch" ? "⇄" : "▣"}</span><span>{device.name}</span></div></td>
                    <td><span className="type-label">{device.device_type}</span></td>
                    <td className="ip-cell">{device.ip_address}</td>
                    <td><span className={`status-pill ${device.status}`}><i />{device.status}</span></td>
                    <td className="id-cell" title={device.device_id}>{device.device_id.slice(0, 8)}…</td>
                  </tr>
                ))}
                {!isLoading && !error && devices.length === 0 && <tr><td className="empty-cell" colSpan={5}><span className="empty-mark">⌕</span><strong>{filtersActive ? "No matching devices" : "No devices registered yet"}</strong><span>{filtersActive ? "Try a different search or clear your filters." : "Add a device to start building your inventory."}</span>{filtersActive && <button className="empty-clear" onClick={clearFilters}>Clear filters</button>}</td></tr>}
                {isLoading && devices.length === 0 && <tr><td className="empty-cell loading-cell" colSpan={5}><span className="spinner" /> Loading inventory…</td></tr>}
              </tbody>
            </table>
          </div>
          <div className="table-caption"><span>Showing filtered inventory</span><span>Data synced from NetPulse API <i className="live-dot" /></span></div>
        </section>
        <footer className="page-footer"><span>NETPULSE OPERATIONS</span><span>DEVICE MANAGEMENT <b>·</b> v1.0</span></footer>
      </main>

      {isFormOpen && <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget && !isSubmitting) setIsFormOpen(false); }}>
        <section className="device-dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title">
          <div className="dialog-heading"><div><p className="eyebrow">INVENTORY ENTRY</p><h2 id="dialog-title">Add a device</h2></div><button className="close-button" onClick={() => setIsFormOpen(false)} aria-label="Close form" disabled={isSubmitting}>×</button></div>
          <p className="dialog-copy">Register a network device in your inventory.</p>
          <form onSubmit={submitDevice}>
            <label className="form-field"><span>Device name <b>*</b></span><input name="name" placeholder="e.g. Chennai-Edge-Router" required maxLength={100} autoFocus /></label>
            <div className="form-row">
              <label className="form-field"><span>Device type <b>*</b></span><select name="device_type" required defaultValue="router"><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
              <label className="form-field"><span>IP address <b>*</b></span><input name="ip_address" placeholder="192.168.1.1" required inputMode="decimal" pattern="(?:[0-9]{1,3}\.){3}[0-9]{1,3}" title="Enter an IPv4 address" /></label>
            </div>
            {formError && <p className="form-error" role="alert">{formError}</p>}
            <div className="dialog-actions"><button className="secondary-button" type="button" onClick={() => setIsFormOpen(false)} disabled={isSubmitting}>Cancel</button><button className="primary-button" type="submit" disabled={isSubmitting}>{isSubmitting ? <><span className="button-spinner" /> Adding…</> : <><span className="plus-sign" aria-hidden="true">+</span> Add device</>}</button></div>
          </form>
        </section>
      </div>}
    </div>
  );
}

export default App;