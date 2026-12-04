// Campus map hero (Streamlit custom component v2).
// Python sends `data` on every run; the map is built once and then only updated.
// State "selected" = the sensor whose card is open. Trigger "open" = the user asked for its analysis.

const MAPLIBRE = "https://esm.sh/maplibre-gl@4.7.1";
const MAPLIBRE_CSS = "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css";
const TILES = "https://wmts.geo.admin.ch/1.0.0/ch.swisstopo.swissimage/default/current/3857/{z}/{x}/{y}.jpeg";

const svg = (paths, size = 16, extra = "") =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" ` +
  `stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${paths}</svg>`;
const ICON = {
  wind: '<path d="M12.8 19.6A2 2 0 1 0 14 16H2"/><path d="M17.5 8a2.5 2.5 0 1 1 2 4H2"/><path d="M9.8 4.4A2 2 0 1 1 11 8H2"/>',
  pin: '<path d="M20 10c0 5-5.5 10.2-7.4 11.8a1 1 0 0 1-1.2 0C9.5 20.2 4 15 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
  gust: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  calm: '<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>',
  temp: '<path d="M14 4v10.5a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z"/>',
  battery: '<rect width="16" height="10" x="2" y="7" rx="2"/><path d="M22 11v2"/>',
  tune: '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
  signal: '<path d="M2 20h.01M7 20v-4M12 20v-8M17 20V8M22 4v16"/>',
  check: '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.5 2.5 4.5-5"/>',
  off: '<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/>',
  arrow: '<path d="M12 20V4M5 11l7-7 7 7"/>',
  chart: '<path d="M7 17V11M12 17V7M17 17v-4"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
};

const fmt = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v) ? "–" : Number(v).toFixed(d));
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

const METRICS = {
  wind: { label: "Wind", get: (s) => s.now?.speed, unit: "m/s", d: 1 },
  gust: { label: "Gusts", get: (s) => s.now?.gust, unit: "m/s", d: 1 },
  temp: { label: "Temperature", get: (s) => s.now?.temp, unit: "°C", d: 1 },
};

// ---------------------------------------------------------------- aerial close-up of one spot
function tilePhoto(lat, lon, w, h, z = 19) {
  const n = 2 ** z;
  const cx = ((lon + 180) / 360) * n * 256;
  const r = (lat * Math.PI) / 180;
  const cy = ((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * n * 256;
  const left = cx - w / 2, top = cy - h / 2;
  let html = "";
  for (let tx = Math.floor(left / 256); tx <= Math.floor((left + w) / 256); tx++) {
    for (let ty = Math.floor(top / 256); ty <= Math.floor((top + h) / 256); ty++) {
      const src = TILES.replace("{z}", z).replace("{x}", tx).replace("{y}", ty);
      html += `<img alt="" src="${src}" style="left:${tx * 256 - left}px;top:${ty * 256 - top}px">`;
    }
  }
  return html;
}

function sparkline(values, w = 120, h = 34) {
  const v = values.filter((x) => x !== null && !Number.isNaN(x));
  if (v.length < 2) return "";
  const max = Math.max(...v, 1), min = 0;
  const pts = values.map((x, i) => [(i / (values.length - 1)) * w, h - 3 - ((x - min) / (max - min)) * (h - 6)]);
  const d = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join("");
  const area = `${d}L${w},${h}L0,${h}Z`;
  return `<svg class="spark" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true">
    <path d="${area}" fill="#1d1d1f" opacity="0.06"/><path d="${d}" fill="none" stroke="#1d1d1f" stroke-width="1.6" stroke-linejoin="round"/></svg>`;
}

// ---------------------------------------------------------------- the card
function cardHTML(s) {
  const badge = s.online
    ? `<span class="badge"><span class="dot${s.status === "Late" ? " warn" : ""}"></span>${esc(s.status)}</span>`
    : `<span class="badge"><span class="dot warn"></span>${esc(s.status)}</span>`;
  const day = s.day;
  const stat = (icon, v, unit, label) =>
    `<div class="stat"><div class="ic">${svg(ICON[icon], 15)}</div>
      <div class="v">${v}<span class="u">${unit}</span></div><div class="l">${label}</div></div>`;
  const chip = (icon, text, warn = false) => `<span class="chip${warn ? " warn" : ""}">${svg(ICON[icon], 15)}${esc(text)}</span>`;
  const chips = [
    chip(s.online ? "check" : "off", s.online ? `Sending, ${s.age}` : `Last message ${s.age}`, !s.online),
    s.battery !== null ? chip("battery", `Battery ${fmt(s.battery, 2)} V`, s.low_battery) : "",
    chip("tune", s.calibration_due ? "Calibration due" : `Calibration ${s.calibration.toLowerCase()}`, s.calibration_due),
    s.received !== null ? chip("signal", `${fmt(s.received, 0)}% received`) : "",
  ].join("");
  return `
    <div class="card-scroll">
      <div class="photo" role="img" aria-label="Aerial photo of the spot where ${esc(s.name)} is mounted">
        ${tilePhoto(s.lat, s.lon, 360, 150)}<span class="pin"></span><span class="credit">© swisstopo</span>
      </div>
      <div class="body">
        <div class="title-row"><h2>${esc(s.name)}</h2>${badge}</div>
        <p class="where">${svg(ICON.pin, 15)}EPFL campus, Lausanne</p>
        <p class="about">${esc(s.about)}</p>
        <p class="period">Last 24 hours</p>
        <div class="stats">
          ${stat("wind", fmt(day?.mean), "m/s", "Mean wind")}
          ${stat("gust", fmt(day?.max_gust), "m/s", "Top gust")}
          ${stat("calm", fmt(day?.calm, 0), "%", "Calm time")}
        </div>
        <div class="rule"></div>
        <div class="chips">${chips}</div>
      </div>
    </div>
    <div class="foot">
      <div class="spark-wrap"><div class="spark-label">Wind, hour by hour</div>${sparkline(day?.series ?? [])}</div>
      <button class="cta" type="button">Open analysis<span class="knob">${svg(ICON.chart, 18)}</span></button>
    </div>`;
}

function bubbleHTML(s) {
  const cell = (v, unit, label) =>
    `<div class="cell"><div class="bv">${v}<span class="bu">${unit}</span></div><div class="bl">${label}</div></div>`;
  if (!s.now) return `<div class="bubble">${cell("–", "", "No reading yet")}</div>`;
  return `<div class="bubble">
    ${cell(fmt(s.now.speed), "m/s", "Wind now")}
    ${cell(esc(s.now.compass), "", "Coming from")}
    ${cell(fmt(s.now.temp), "°C", "Temperature")}
  </div>`;
}

function pinHTML(s, metric) {
  const m = METRICS[metric];
  const v = m.get(s);
  const arrow = s.now && metric !== "temp"
    ? `<span class="arr" style="transform:rotate(${(s.now.dir + 180) % 360}deg)">${svg(ICON.arrow, 15)}</span>`
    : `<span class="arr">${svg(ICON[metric === "temp" ? "temp" : "off"], 15)}</span>`;
  return `<span class="cap">${arrow}${fmt(v, m.d)}<span class="unit">${m.unit}</span></span><span class="stem"></span><span class="base"></span>`;
}

// ---------------------------------------------------------------- app
async function createApp(root, component) {
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = MAPLIBRE_CSS;
  root.prepend(link);

  const hero = root.querySelector(".hero");
  hero.innerHTML = `
    <div class="map" aria-label="Aerial map of the EPFL campus with the wind sensors"></div>
    <aside class="card" aria-live="polite"></aside>
    <div class="bar">
      <div class="seg" role="group" aria-label="What the pins show">
        ${Object.entries(METRICS).map(([k, m]) => `<button type="button" data-m="${k}">${m.label}</button>`).join("")}
      </div>
      <div class="status"></div>
    </div>
    <div class="zoom"><button type="button" data-z="1" aria-label="Zoom in">${svg(ICON.plus, 18)}</button>
      <button type="button" data-z="-1" aria-label="Zoom out">${svg(ICON.minus, 18)}</button></div>`;

  const { default: maplibregl } = await import(MAPLIBRE);
  const app = { component, data: null, metric: "wind", selected: null, markers: {}, bubble: null };
  const map = new maplibregl.Map({
    container: hero.querySelector(".map"),
    style: {
      version: 8,
      sources: { photo: { type: "raster", tiles: [TILES], tileSize: 256, maxzoom: 20, attribution: "© swisstopo" } },
      layers: [{ id: "photo", type: "raster", source: "photo", paint: { "raster-saturation": -0.15 } }],
    },
    center: [6.5655, 46.5197], zoom: 16.4, attributionControl: { compact: false },
    dragRotate: false, pitchWithRotate: false,
    cooperativeGestures: true,   // the page scrolls past the map; Ctrl/Cmd + scroll or two fingers move it
  });
  map.touchZoomRotate.disableRotation();
  // Until the user moves the map, keep all sensors in view whenever the map changes size
  // (the page layout settles after the first draw, and phones switch the layout).
  app.autoFit = true;
  map.on("movestart", (e) => { if (e.originalEvent) app.autoFit = false; });
  new ResizeObserver(() => { map.resize(); if (app.autoFit) fitAll(app); }).observe(hero.querySelector(".map"));
  app.map = map;
  app.lib = maplibregl;

  hero.querySelectorAll(".zoom button").forEach((b) =>
    b.addEventListener("click", () => map.easeTo({ zoom: map.getZoom() + Number(b.dataset.z), duration: 250 })));
  hero.querySelectorAll(".seg button").forEach((b) =>
    b.addEventListener("click", () => { app.metric = b.dataset.m; render(app); }));

  app.select = (id, fly = true) => {
    app.selected = id;
    app.component.setStateValue("selected", id);
    render(app);
    const s = app.data.sensors.find((x) => x.id === id);
    if (fly && s) map.easeTo({ center: [s.lon, s.lat], offset: narrow(app) ? [0, 40] : [190, 40], duration: 450 });
  };
  return app;
}

// On phones the card sits under the map instead of over it (see the media query in hero.css).
const narrow = (app) => app.root.querySelector(".hero").clientWidth < 760;

function fitAll(app) {
  const s = app.data?.sensors ?? [];
  if (!s.length) return;
  const b = new app.lib.LngLatBounds();
  s.forEach((x) => b.extend([x.lon, x.lat]));
  const pad = narrow(app) ? { top: 140, bottom: 40, left: 60, right: 60 } : { top: 120, bottom: 120, left: 460, right: 120 };
  app.map.fitBounds(b, { padding: pad, maxZoom: 17.2, duration: 0 });
}

function render(app) {
  const { data, map, lib } = app;
  const hero = app.root.querySelector(".hero");
  if (hero.style.height !== `${data.height}px`) {
    hero.style.height = `${data.height}px`;
    map.resize();
  }
  const sensors = data.sensors;
  if (!sensors.find((s) => s.id === app.selected)) app.selected = sensors[0]?.id;
  const sel = sensors.find((s) => s.id === app.selected);

  hero.querySelectorAll(".seg button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.m === app.metric)));
  const allOn = data.online === data.total;
  hero.querySelector(".status").innerHTML =
    `<span class="dot${allOn ? "" : " warn"}"></span>${data.online} of ${data.total} sensors sending`;

  for (const s of sensors) {
    let mk = app.markers[s.id];
    if (!mk) {
      const el = document.createElement("div");
      el.className = "mk";
      el.tabIndex = 0;
      el.setAttribute("role", "button");
      el.addEventListener("click", (e) => { e.stopPropagation(); app.select(s.id); });
      el.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); app.select(s.id); } });
      mk = new lib.Marker({ element: el, anchor: "bottom" }).setLngLat([s.lon, s.lat]).addTo(map);
      app.markers[s.id] = mk;
    }
    const el = mk.getElement();
    // classList, not className: MapLibre keeps its own maplibregl-marker class on this element
    el.classList.toggle("on", s.id === app.selected);
    el.classList.toggle("off", !s.online);
    el.setAttribute("aria-label", `${s.name}: open its card`);
    el.innerHTML = pinHTML(s, app.metric);
    el.style.zIndex = s.id === app.selected ? 2 : 1;
  }

  if (sel) {
    const card = hero.querySelector(".card");
    card.innerHTML = cardHTML(sel);
    card.querySelector(".cta").addEventListener("click", () => app.component.setTriggerValue("open", sel.id));
    const el = document.createElement("div");
    el.innerHTML = bubbleHTML(sel);
    if (app.bubble) app.bubble.remove();
    app.bubble = new lib.Marker({ element: el, anchor: "bottom", offset: [0, -74] })
      .setLngLat([sel.lon, sel.lat]).addTo(map);
  }
}

export default function (component) {
  const { data, parentElement } = component;
  const root = parentElement;
  if (!root.__hero) {
    root.__hero = createApp(root, component).then((app) => {
      app.root = root;
      return app;
    });
  }
  root.__hero.then((app) => {
    app.component = component;
    const first = app.data === null;
    app.data = data;
    if (first) {
      app.selected = data.selected;
      fitAll(app);
    }
    render(app);
  });
}
