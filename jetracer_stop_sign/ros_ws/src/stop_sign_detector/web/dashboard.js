async function fetchJson(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }
  return res.json();
}

function fmtPercent(v) {
  return `${Number(v).toFixed(1)}%`;
}

function fmtBytes(bytes) {
  const value = Number(bytes || 0);
  const units = ["B", "KB", "MB", "GB", "TB"];
  let size = value;
  let idx = 0;
  while (size >= 1024 && idx < units.length - 1) {
    size /= 1024;
    idx += 1;
  }
  return `${size.toFixed(size >= 10 || idx === 0 ? 0 : 1)} ${units[idx]}`;
}

function fmtAge(v) {
  if (v === null || v === undefined) return "--";
  return `${Number(v).toFixed(1)} s`;
}

function badgeClass(status) {
  if (status === "ok") return "status-pill status-ok";
  if (status === "warn") return "status-pill status-warn";
  if (status === "down") return "status-pill status-down";
  return "status-pill status-neutral";
}

function setText(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}

function renderHealth(items) {
  const root = document.getElementById("healthGrid");
  root.innerHTML = "";
  items.forEach((item) => {
    const card = document.createElement("div");
    card.className = "health-card";
    card.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
        <h3>${item.name}</h3>
        <span class="${badgeClass(item.status)}">${item.status.toUpperCase()}</span>
      </div>
      <div class="detail">${item.detail}</div>
    `;
    root.appendChild(card);
  });
}

function renderProcesses(processes) {
  const root = document.getElementById("processGrid");
  root.innerHTML = "";
  Object.entries(processes).forEach(([name, proc]) => {
    const card = document.createElement("div");
    card.className = "process-card";
    const status = proc.running ? "ok" : (proc.managed ? "warn" : "neutral");
    card.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
        <h3>${name}</h3>
        <span class="${badgeClass(status)}">${proc.running ? "RUNNING" : (proc.managed ? "STOPPED" : "IDLE")}</span>
      </div>
      <div class="detail mono">PID: ${proc.pid ?? "--"}</div>
      <div class="detail mono">Log: ${proc.log_path || "--"}</div>
      <div class="detail mono">Cmd: ${(proc.command || []).join(" ") || "--"}</div>
    `;
    root.appendChild(card);
  });
}

function renderCpuCores(cores) {
  const root = document.getElementById("cpuCoreList");
  root.innerHTML = "";
  cores.forEach((core) => {
    const item = document.createElement("div");
    item.className = "mini-item mono";
    item.textContent = `${core.name}: ${fmtPercent(core.percent)}`;
    root.appendChild(item);
  });
}

function renderNetwork(network) {
  const urls = document.getElementById("networkUrls");
  const interfaces = document.getElementById("networkInterfaces");
  urls.innerHTML = "";
  interfaces.innerHTML = "";

  (network.urls || []).forEach((url) => {
    const item = document.createElement("div");
    item.className = "network-item mono";
    item.textContent = url;
    urls.appendChild(item);
  });

  (network.interfaces || []).forEach((iface) => {
    const item = document.createElement("div");
    item.className = "mini-item mono";
    const addrs = (iface.addresses || [])
      .filter((a) => a.local)
      .map((a) => `${a.family}:${a.local}/${a.prefixlen}`)
      .join(" | ");
    item.textContent = `${iface.name} [${iface.state}] ${addrs || "no address"}`;
    interfaces.appendChild(item);
  });
}

async function refreshStatus() {
  try {
    const data = await fetchJson("/api/status");

    const estop = data.motors.estop_active ? "ACTIVE" : "Released";
    const estopBadge = document.getElementById("estopBadge");
    estopBadge.textContent = estop;
    estopBadge.className = badgeClass(data.motors.estop_active ? "warn" : "ok");

    setText("uptimeValue", data.uptime);
    setText("cameraTopic", data.camera.topic);
    setText("cameraFps", data.camera.fps);
    setText("cameraSize", `${data.camera.width} x ${data.camera.height}`);

    setText("detObjects", data.detection.current_objects);
    setText("detDetected", data.detection.detected ? "yes" : "no");
    setText("detConf", data.detection.confidence.toFixed(3));
    setText("detArea", data.detection.bbox_area_ratio.toFixed(4));
    setText("detMs", data.detection.inference_ms.toFixed(1));
    setText("detEvents", data.detection.events_total);
    setText("stopState", data.detection.stop_state);
    const b = data.detection.bbox;
    setText("detBox", `${b.x}, ${b.y}, ${b.w}, ${b.h}`);

    setText("cmdTopic", data.motors.active_cmd.topic || "--");
    setText("cmdLinear", Number(data.motors.active_cmd.linear_x).toFixed(3));
    setText("cmdAngular", Number(data.motors.active_cmd.angular_z).toFixed(3));
    setText("motorLset", data.motors.motor_feedback.lset.value);
    setText("motorRset", data.motors.motor_feedback.rset.value);
    setText("motorLvel", data.motors.motor_feedback.lvel.value);
    setText("motorRvel", data.motors.motor_feedback.rvel.value);

    setText("cpuTotal", fmtPercent(data.performance.cpu.total));
    setText("loadAvg", data.loadavg.join(" / "));
    setText(
      "ramUsage",
      `${fmtBytes(data.performance.memory.mem_used)} / ${fmtBytes(data.performance.memory.mem_total)} (${fmtPercent(data.performance.memory.mem_percent)})`
    );
    setText(
      "swapUsage",
      `${fmtBytes(data.performance.memory.swap_used)} / ${fmtBytes(data.performance.memory.swap_total)} (${fmtPercent(data.performance.memory.swap_percent)})`
    );
    setText(
      "diskUsage",
      `${fmtBytes(data.performance.disk.disk_used)} / ${fmtBytes(data.performance.disk.disk_total)} (${fmtPercent(data.performance.disk.disk_percent)})`
    );
    setText(
      "tempList",
      (data.performance.temperatures || []).slice(0, 4).map((t) => `${t.name}:${t.temp_c}C`).join(" | ") || "--"
    );

    setText("hostName", data.network.hostname || "--");
    setText("wifiSsid", data.network.ssid || "--");
    setText("defaultRoute", data.network.default_route || "--");

    renderHealth(data.health || []);
    renderProcesses(data.processes || {});
    renderCpuCores(data.performance.cpu.per_core || []);
    renderNetwork(data.network || {});

    const preview = document.getElementById("cameraPreview");
    preview.src = `/api/camera.jpg?t=${Date.now()}`;
  } catch (err) {
    const result = document.getElementById("actionResult");
    result.textContent = `Status refresh failed: ${err.message}`;
  }
}

async function sendAction(action) {
  const result = document.getElementById("actionResult");
  result.textContent = `Running ${action} ...`;
  try {
    const data = await fetchJson(`/api/action/${action}`, { method: "POST" });
    result.textContent = data.message;
    refreshStatus();
  } catch (err) {
    result.textContent = `${action} failed: ${err.message}`;
  }
}

document.querySelectorAll("[data-action]").forEach((btn) => {
  btn.addEventListener("click", () => sendAction(btn.dataset.action));
});

refreshStatus();
setInterval(refreshStatus, 1000);
