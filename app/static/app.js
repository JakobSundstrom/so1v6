/* SO1V6 ruttplanerare, v1. */
const MAP_START = { lat: 64.7507, lon: 20.9528 };
let mode = "ledning";
let poles = [];
let waypoints = [];
let userHome = null; // {lat, lon} när användaren satt startpunkt, annars null
let compiled = null;
let preflightOk = false;
let markers = [];
let homeMarker = null;
let trackLayer = null;
let poleLine = null;
let fenceLayer = null;
let vehicleMarker = null;
let planTimer = null;
let placingHome = false;

const $ = (id) => document.getElementById(id);

const houseIcon = (auto) =>
  L.divIcon({
    className: "home-icon",
    html: `<div class="home-pin${auto ? " auto" : ""}" title="Startpunkt (hem)"><span>⌂</span></div>`,
    iconSize: [32, 32],
    iconAnchor: [16, 28],
    popupAnchor: [0, -24],
  });

const map = L.map("map", { zoomControl: true }).setView([MAP_START.lat, MAP_START.lon], 16);
const osm = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: "&copy; OpenStreetMap",
}).addTo(map);
const esri = L.tileLayer(
  "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
  { maxZoom: 19, attribution: "Tiles &copy; Esri" }
);
L.control.layers({ "Karta (OSM)": osm, "Satellit (Esri)": esri }).addTo(map);

map.on("click", (ev) => {
  if (placingHome || !userHome) {
    setUserHome(ev.latlng.lat, ev.latlng.lng);
    setPlacingHome(false);
    return;
  }
  addPoint(ev.latlng.lat, ev.latlng.lng);
});

function params() {
  return {
    survey_alt_m: num("p-alt", 30),
    offset_m: num("p-offset", 25),
    offset_side: $("p-side").value,
    speed_m_s: num("p-speed", 5),
    photo_spacing_m: num("p-photo", 20),
    pole_hover_s: num("p-hover", 3),
    camera_yaw_deg: num("p-cam", -30),
    geofence_radius_m: num("p-fence", 400),
    geofence_alt_max_m: 120,
    rtl_at_end: true,
  };
}

function num(id, fallback) {
  const v = parseFloat($(id).value);
  return Number.isFinite(v) ? v : fallback;
}

function effectiveHome() {
  if (userHome) return { lat: userHome.lat, lon: userHome.lon, alt_m: 20, source: "user", set: true };
  if (compiled && compiled.home) {
    return {
      lat: compiled.home.lat,
      lon: compiled.home.lon,
      alt_m: compiled.home.alt_m || 20,
      source: compiled.home.source || "auto",
      set: false,
    };
  }
  return null;
}

function routePayload() {
  const r = {
    name: mode === "ledning" ? "ledning" : "fria-punkter",
    mode,
    params: params(),
  };
  if (userHome) {
    r.home = { lat: userHome.lat, lon: userHome.lon, alt_m: 20, source: "user", set: true };
  }
  if (mode === "ledning") r.poles = poles.map((p, i) => ({ id: i + 1, lat: p.lat, lon: p.lon, height_m: 12 }));
  else r.waypoints = waypoints.map((p, i) => ({ id: i + 1, lat: p.lat, lon: p.lon, alt_m: params().survey_alt_m, hold_s: 0 }));
  return r;
}

function setPlacingHome(on) {
  placingHome = on;
  syncHomeUi();
}

function setUserHome(lat, lon) {
  userHome = { lat, lon };
  syncHomeUi();
  refreshHomeMarker();
  schedulePlan();
}

function syncHomeUi() {
  $("btn-set-home").classList.toggle("active", placingHome);
  document.querySelector(".map-wrap").classList.toggle("placing-home", placingHome || !userHome);
  $("mode-hint").textContent = (!userHome || placingHome)
    ? "Klicka för att sätta startpunkt"
    : modeHint();
  const h = effectiveHome();
  $("home-sub").textContent = h
    ? `Startpunkt: ${h.lat.toFixed(5)}, ${h.lon.toFixed(5)}`
    : "Startpunkt: inte satt — klicka i kartan";
}

function refreshHomeMarker() {
  const h = effectiveHome();
  if (homeMarker) {
    map.removeLayer(homeMarker);
    homeMarker = null;
  }
  if (!h) return;
  homeMarker = L.marker([h.lat, h.lon], {
    draggable: true,
    icon: houseIcon(false),
    title: "Startpunkt (hem)",
    zIndexOffset: 600,
  })
    .addTo(map)
    .bindPopup("Startpunkt (hem).<br>Dra för att flytta, eller välj «Flytta startpunkt».");
  homeMarker.on("dragend", () => {
    const ll = homeMarker.getLatLng();
    setUserHome(ll.lat, ll.lng);
  });
}

function addPoint(lat, lon) {
  const arr = mode === "ledning" ? poles : waypoints;
  arr.push({ lat, lon });
  refreshMarkers();
  schedulePlan();
}

function removePoint(idx) {
  const arr = mode === "ledning" ? poles : waypoints;
  arr.splice(idx, 1);
  refreshMarkers();
  schedulePlan();
}

function refreshMarkers() {
  markers.forEach((m) => map.removeLayer(m));
  markers = [];
  const arr = mode === "ledning" ? poles : waypoints;
  const label = mode === "ledning" ? "Stolpe" : "Punkt";
  arr.forEach((p, idx) => {
    const m = L.marker([p.lat, p.lon], { draggable: true, title: `${label} ${idx + 1}` })
      .addTo(map)
      .bindPopup(`${label} ${idx + 1}<br><button type="button" data-idx="${idx}" class="rm">Ta bort</button>`);
    m.on("dragend", () => {
      const ll = m.getLatLng();
      arr[idx] = { lat: ll.lat, lon: ll.lng };
      schedulePlan();
    });
    m.on("popupopen", () => {
      const btn = document.querySelector(".leaflet-popup-content .rm");
      if (btn) btn.onclick = () => { removePoint(idx); };
    });
    markers.push(m);
  });
}

function modeHint() {
  return mode === "ledning"
    ? "Klicka i kartan för att lägga stolpar. Dra för att flytta, öppna en markör och välj Ta bort."
    : "Klicka i kartan för att lägga vägpunkter i ordning. Dra för att flytta, öppna en markör och välj Ta bort.";
}

function setMode(next) {
  mode = next;
  document.querySelectorAll(".mode").forEach((b) => b.classList.toggle("active", b.dataset.mode === next));
  syncHomeUi();
  const lineOnly = next === "ledning";
  ["p-offset", "p-side", "p-photo", "p-hover", "p-cam"].forEach((id) => {
    $(id).disabled = !lineOnly;
    $(id).closest("label").style.opacity = lineOnly ? "1" : "0.5";
  });
  refreshMarkers();
  schedulePlan();
}

document.querySelectorAll(".mode").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
["p-alt", "p-offset", "p-side", "p-speed", "p-photo", "p-hover", "p-cam", "p-fence"].forEach((id) => {
  $(id).addEventListener("input", schedulePlan);
  $(id).addEventListener("change", schedulePlan);
});
$("btn-set-home").onclick = () => setPlacingHome(!placingHome);

function schedulePlan() {
  clearTimeout(planTimer);
  planTimer = setTimeout(refreshPlan, 120);
}

async function refreshPlan() {
  const arr = mode === "ledning" ? poles : waypoints;
  if ((mode === "ledning" && arr.length < 2) || (mode === "fria" && arr.length < 1)) {
    compiled = null;
    preflightOk = false;
    drawTrack(null);
    refreshHomeMarker();
    syncHomeUi();
    $("checks").innerHTML = "";
    if ($("legs")) $("legs").innerHTML = "";
    $("summary").textContent = !userHome
      ? "Klicka för att sätta startpunkt."
      : (mode === "ledning" ? "Lägg minst två stolpar." : "Lägg minst en vägpunkt.");
    renderFailBanner(null);
    updateButtons();
    return;
  }
  try {
    const res = await fetch("/api/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ route: routePayload() }),
    });
    const data = await res.json();
    if (!res.ok && !data.preflight) throw new Error(data.error || res.statusText);
    compiled = data;
    preflightOk = Boolean(data.preflight && data.preflight.ok);
    renderChecks(data);
    renderFailBanner(data);
    drawTrack(data, preflightOk);
    refreshHomeMarker();
    syncHomeUi();
    updateButtons();
  } catch (err) {
    showMsg(String(err.message || err), true);
    preflightOk = false;
    renderFailBanner({ preflight: { ok: false, checks: [{ ok: false, short: String(err.message || err) }] } });
    updateButtons();
  }
}

function renderChecks(data) {
  const ul = $("checks");
  ul.innerHTML = "";
  for (const c of (data.preflight && data.preflight.checks) || []) {
    const li = document.createElement("li");
    li.className = c.ok ? "ok" : "bad";
    const text = c.ok ? c.detail : (c.short || c.detail);
    li.innerHTML = `<span class="lbl">${c.ok ? "✓" : "✗"} ${escapeHtml(c.label)}</span><span class="det">${escapeHtml(text)}</span>`;
    ul.appendChild(li);
  }
  renderLegs(data);
  const d = data.distances || {};
  const b = data.battery || {};
  const tmin = ((data.preflight && data.preflight.time_s) || 0) / 60;
  $("summary").textContent =
    `Totalt ${fmt(d.total_m, 0)} m · ca ${fmt(tmin, 1)} min · ${fmt(b.total_mah, 0)} mAh` +
    (preflightOk ? " (ut + rutt + hem)." : " · rutten är underkänd.");
}

function renderLegs(data) {
  const ul = $("legs");
  if (!ul) return;
  ul.innerHTML = "";
  const legs = data.legs || [];
  for (const Lleg of legs) {
    const li = document.createElement("li");
    const dist = Lleg.distance_m > 0.5 ? `${fmt(Lleg.distance_m, 0)} m` : "—";
    const sec = Lleg.time_s >= 60 ? `${fmt(Lleg.time_s / 60, 1)} min` : `${fmt(Lleg.time_s, 0)} s`;
    li.innerHTML = `<span>${escapeHtml(Lleg.label)}</span><span>${dist} · ${sec} · ${fmt(Lleg.mah, 0)} mAh</span>`;
    ul.appendChild(li);
  }
  if (legs.length) {
    const d = data.distances || {};
    const b = data.battery || {};
    const tmin = ((data.preflight && data.preflight.time_s) || 0);
    const tot = document.createElement("li");
    tot.className = "total";
    tot.innerHTML = `<span>Totalt</span><span>${fmt(d.total_m, 0)} m · ${fmt(tmin / 60, 1)} min · ${fmt(b.total_mah, 0)} mAh</span>`;
    ul.appendChild(tot);
  }
}

function renderFailBanner(data) {
  const box = $("fail-banner");
  const fails = ((data && data.preflight && data.preflight.checks) || []).filter((c) => !c.ok);
  if (!fails.length || preflightOk) {
    box.hidden = true;
    box.innerHTML = "";
    return;
  }
  const items = fails.map((c) => `<li>${escapeHtml(c.short || c.detail)}</li>`).join("");
  box.innerHTML = `<p>Simulera och exportera är spärrade:</p><ul>${items}</ul>`;
  box.hidden = false;
}

function drawTrack(data, ok) {
  if (trackLayer) { map.removeLayer(trackLayer); trackLayer = null; }
  if (poleLine) { map.removeLayer(poleLine); poleLine = null; }
  if (fenceLayer) { map.removeLayer(fenceLayer); fenceLayer = null; }
  const color = ok ? "#3d8fd1" : "#e25c5c";
  if (data && data.poles && data.poles.length >= 2) {
    poleLine = L.polyline(data.poles.map((p) => [p.lat, p.lon]), {
      color: "#f0c14a", weight: 3, dashArray: "6 6",
    }).addTo(map);
  }
  const boundsPts = [];
  const h = (data && data.home) || effectiveHome();
  if (data && data.points && data.points.length) {
    const latlngs = data.points.map((p) => [p.lat, p.lon]);
    latlngs.forEach((ll) => boundsPts.push(ll));
    trackLayer = L.layerGroup();
    const first = latlngs[0];
    const last = latlngs[latlngs.length - 1];
    if (h) {
      trackLayer.addLayer(L.polyline([[h.lat, h.lon], first], {
        color, weight: 3, dashArray: "8 10", opacity: 0.95,
      }).bindTooltip("Ut till rutten", { sticky: true }));
      trackLayer.addLayer(L.polyline([last, [h.lat, h.lon]], {
        color, weight: 3, dashArray: "8 10", opacity: 0.95,
      }).bindTooltip("Tillbaka till hem", { sticky: true }));
      boundsPts.push([h.lat, h.lon]);
    }
    trackLayer.addLayer(L.polyline(latlngs, { color, weight: 4 }));
    data.points.forEach((p) => {
      trackLayer.addLayer(
        L.circleMarker([p.lat, p.lon], {
          radius: p.is_pole ? 6 : 4,
          color,
          fillColor: p.is_pole ? color : "#fff",
          fillOpacity: 0.9,
          weight: 2,
        }).bindTooltip(p.is_pole ? `Stolpe ${p.pole_id}, hovra ${p.hold_s} s` : `Foto s=${fmt(p.station_m, 0)} m`)
      );
    });
    trackLayer.addTo(map);
  }
  const r = params().geofence_radius_m;
  if (h) {
    fenceLayer = L.circle([h.lat, h.lon], {
      radius: r, color: ok ? "#f0c14a" : "#e25c5c", weight: 2, dashArray: "4 6", fill: false,
    }).addTo(map);
    boundsPts.push([h.lat, h.lon]);
  }
  if (boundsPts.length) {
    const b = L.latLngBounds(boundsPts);
    if (!map.getBounds().contains(b)) map.fitBounds(b.pad(0.35));
  }
}

function updateButtons() {
  $("btn-sim").disabled = !preflightOk;
  $("btn-export").disabled = !preflightOk;
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function fmt(v, n) {
  const x = Number(v);
  return Number.isFinite(x) ? x.toFixed(n) : "—";
}

function showMsg(text, bad) {
  const el = $("status-msg");
  el.hidden = !text;
  el.textContent = text || "";
  el.className = "status-msg " + (bad ? "bad" : "ok");
}

$("btn-clear").onclick = () => {
  poles = [];
  waypoints = [];
  compiled = null;
  refreshMarkers();
  schedulePlan();
};

$("btn-sim").onclick = async () => {
  showMsg("Startar simulering mot SITL…");
  try {
    const res = await fetch("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ route: routePayload(), wait_qgc: 5 }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) throw new Error(data.error || "Simulering avvisad");
    showMsg(data.message || "Simulering startad.", false);
  } catch (err) {
    showMsg(String(err.message || err), true);
  }
};

$("btn-rtl").onclick = async () => {
  try {
    const res = await fetch("/api/rtl", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    const data = await res.json();
    if (!res.ok || !data.ok) throw new Error(data.error || "RTL misslyckades");
    showMsg("RTL begärt i SITL.", false);
  } catch (err) {
    showMsg(String(err.message || err), true);
  }
};

$("btn-export").onclick = async () => {
  const name = prompt("Namn på rutten", mode === "ledning" ? "ledning" : "fria");
  if (name === null) return;
  try {
    const res = await fetch("/api/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ route: routePayload(), name }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) throw new Error(data.error || "Export misslyckades");
    downloadText(`${safeFile(name)}.plan`, JSON.stringify(data.plan, null, 2), "application/json");
    downloadText(`${safeFile(name)}.waypoints`, data.waypoints, "text/plain");
    showMsg(`Sparad i ${data.plan_path} och nedladdad.`, false);
  } catch (err) {
    showMsg(String(err.message || err), true);
  }
};

$("btn-save").onclick = async () => {
  const name = prompt("Namn på rutten", mode === "ledning" ? "ledning" : "fria");
  if (name === null) return;
  try {
    const route = routePayload();
    route.name = name;
    const res = await fetch("/api/routes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ route, name }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) throw new Error(data.error || "Kunde inte spara");
    showMsg(`Sparad som ${data.path}`, false);
  } catch (err) {
    showMsg(String(err.message || err), true);
  }
};

$("btn-open").onclick = async () => {
  const box = $("open-dialog");
  const list = $("route-list");
  list.innerHTML = "<li>Laddar…</li>";
  box.hidden = false;
  try {
    const res = await fetch("/api/routes");
    const data = await res.json();
    list.innerHTML = "";
    if (!data.routes || !data.routes.length) {
      list.innerHTML = "<li>Inga sparade rutter ännu.</li>";
      return;
    }
    for (const r of data.routes) {
      const li = document.createElement("li");
      li.textContent = r.name;
      li.onclick = () => openRoute(r.name);
      list.appendChild(li);
    }
  } catch (err) {
    list.innerHTML = `<li>${escapeHtml(err.message)}</li>`;
  }
};
$("btn-open-cancel").onclick = () => { $("open-dialog").hidden = true; };

async function openRoute(name) {
  const res = await fetch("/api/routes/" + encodeURIComponent(name));
  const data = await res.json();
  if (!res.ok || !data.ok) { showMsg(data.error || "Kunde inte öppna", true); return; }
  const r = data.route;
  setMode((r.mode === "fria" || r.mode === "free") ? "fria" : "ledning");
  const p = r.params || r;
  if (p.survey_alt_m != null) $("p-alt").value = p.survey_alt_m;
  if (p.offset_m != null) $("p-offset").value = p.offset_m;
  if (p.offset_side) $("p-side").value = p.offset_side;
  if (p.speed_m_s != null) $("p-speed").value = p.speed_m_s;
  if (p.photo_spacing_m != null) $("p-photo").value = p.photo_spacing_m;
  if (p.pole_hover_s != null) $("p-hover").value = p.pole_hover_s;
  if (p.camera_yaw_deg != null) $("p-cam").value = p.camera_yaw_deg;
  if (p.geofence_radius_m != null) $("p-fence").value = p.geofence_radius_m;
  poles = (r.poles || []).map((x) => ({ lat: x.lat, lon: x.lon }));
  waypoints = (r.waypoints || []).map((x) => ({ lat: x.lat, lon: x.lon }));
  const h = r.home || {};
  if (h.lat != null && h.lon != null) userHome = { lat: h.lat, lon: h.lon };
  else userHome = null;
  syncHomeUi();
  $("open-dialog").hidden = true;
  refreshMarkers();
  schedulePlan();
  showMsg("Öppnade " + name, false);
}

function downloadText(filename, text, type) {
  const blob = new Blob([text], { type });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
}
function safeFile(name) {
  return String(name || "rutt").replace(/[^\wÅÄÖåäö-]+/g, "_").slice(0, 60);
}

const STAGE_LABEL = {
  startar: "Startar…",
  flyttar_hem: "Flyttar hem…",
  väntar_på_GPS: "Väntar på GPS…",
  laddar_upp: "Laddar upp färdplan…",
  väntar_på_QGC: "Väntar så QGC hinner synka…",
  armar: "Armar…",
  flyger: "Flyger",
  RTL: "RTL",
  landad: "Landad",
  fel: "Fel",
};

function updateStage(job) {
  const el = $("sim-stage");
  const stage = job && job.stage;
  const state = job && job.state;
  if (!stage || state === "idle") {
    el.hidden = true;
    el.textContent = "";
    return;
  }
  const label = STAGE_LABEL[stage] || stage;
  el.hidden = false;
  el.classList.toggle("busy", state !== "landed" && state !== "error");
  el.textContent = "Simulering: " + label + (job.error ? " — " + job.error : "");
}

async function pollTelemetry() {
  try {
    const res = await fetch("/api/telemetry");
    const data = await res.json();
    const t = (data && data.telemetry) || {};
    $("t-conn").textContent = t.connected ? "SITL: ansluten" : "SITL: ej ansluten";
    $("t-mode").textContent = "läge " + (t.mode || "—") + (t.armed ? " · armad" : "");
    $("t-alt").textContent = "höjd " + (t.alt_m != null ? fmt(t.alt_m, 1) + " m" : "—");
    const batt = t.battery_pct != null ? fmt(t.battery_pct, 0) + " %" : "—";
    const volt = t.voltage_v != null ? " · " + fmt(t.voltage_v, 2) + " V" : "";
    $("t-batt").textContent = "batteri " + batt + volt;
    const job = t.job || {};
    $("t-job").textContent = job.stage ? "sim: " + (STAGE_LABEL[job.stage] || job.stage) : "";
    updateStage(job);
    if (t.lat != null && t.lon != null) {
      const ll = [t.lat, t.lon];
      if (!vehicleMarker) {
        vehicleMarker = L.circleMarker(ll, { radius: 8, color: "#3dbe7a", fillColor: "#3dbe7a", fillOpacity: 0.9, weight: 2 }).addTo(map);
        vehicleMarker.bindTooltip("SITL");
      } else {
        vehicleMarker.setLatLng(ll);
      }
    }
  } catch (_) {
    $("t-conn").textContent = "SITL: ?, backend svarar inte";
  }
}

setMode("ledning");
pollTelemetry();
setInterval(pollTelemetry, 700);

syncHomeUi();
