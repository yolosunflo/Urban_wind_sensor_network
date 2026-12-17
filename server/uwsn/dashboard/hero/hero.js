// Campus map hero (Streamlit custom component v2).
// Python sends `data` on every run; the map is built once and then only updated.
// Trigger "open" = the user asked for the analysis of one spot.

const MAPLIBRE = "https://esm.sh/maplibre-gl@4.7.1";
const MAPLIBRE_CSS = "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css";
const TILES = "https://wmts.geo.admin.ch/1.0.0/ch.swisstopo.swissimage/default/current/3857/{z}/{x}/{y}.jpeg";

const svg = (paths, size = 16, extra = "") =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" ` +
  `stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${paths}</svg>`;
const ICON = {
  battery: '<rect width="16" height="10" x="2" y="7" rx="2"/><path d="M22 11v2"/>',
  check: '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.5 2.5 4.5-5"/>',
  off: '<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/>',
  close: '<path d="M6 6l12 12M18 6 6 18"/>',
  arrow: '<path d="M12 20V4M5 11l7-7 7 7"/>',
  chart: '<path d="M7 17V11M12 17V7M17 17v-4"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
};

const fmt = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v) ? "–" : Number(v).toFixed(d));
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

const isHotStill = (s) => s.now?.verdict === "Hot and still";
const signed = (v) => (v == null ? "–" : `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(1)}`);
const pct = (v) => fmt(v, 0);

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

function sparkline(values, w = 120, h = 34, dot = false) {
  const v = values.filter((x) => x !== null && !Number.isNaN(x));
  if (v.length < 2) return "";
  const max = Math.max(...v, 1), min = 0;
  const pts = values.map((x, i) => [(i / (values.length - 1)) * w, h - 3 - ((x - min) / (max - min)) * (h - 6)]);
  const d = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join("");
  const area = `${d}L${w},${h}L0,${h}Z`;
  return `<svg class="spark" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true">
    <path d="${area}" fill="currentColor" opacity="0.06"/><path d="${d}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>${
    dot ? `<circle class="tip" cx="${pts.at(-1)[0].toFixed(1)}" cy="${pts.at(-1)[1].toFixed(1)}" r="3.4"/>` : ""}</svg>`;
}

// ---------------------------------------------------------------- the card
function cardHTML(s) {
  const stat = (v, unit, label) =>
    `<div class="stat"><div class="v">${v}<span class="u">${unit}</span></div><div class="l">${label}</div></div>`;
  const chip = (icon, text, warn = false) => `<span class="chip${warn ? " warn" : ""}">${svg(ICON[icon], 15)}${esc(text)}</span>`;
  const ok = s.status === "Online";
  return `
    <div class="card-scroll">
      ${s.photo
        ? `<div class="photo"><img class="shot" src="${esc(s.photo)}" alt="Photo of the sensor ${esc(s.name)} where it is mounted"></div>`
        : `<div class="photo" role="img" aria-label="Aerial photo of the spot where ${esc(s.name)} is mounted">
        ${tilePhoto(s.lat, s.lon, 360, 96)}<span class="pin"></span><span class="credit">© swisstopo</span>
      </div>`}
      <div class="body">
        <h2>${esc(s.name)}</h2>
        <p class="verdict${isHotStill(s) ? " hot" : s.now ? "" : " none"}"><span class="dot"></span>${esc(s.now?.verdict ?? "No reading")} now</p>
        <p class="period">Hot and still, last 7 days</p>
        <div class="stats">
          ${stat(pct(s.share.day), "%", "of the day")}
          ${stat(pct(s.share.night), "%", "of the night")}
        </div>
        <p class="period">Now</p>
        <div class="stats">
          ${stat(fmt(s.now?.speed), "m/s", s.now ? `Wind from ${esc(s.now.from)}` : "Wind")}
          ${stat(fmt(s.now?.temp), "°C", s.now?.warmer == null ? "Temperature" : `${signed(s.now.warmer)} °C vs the others`)}
        </div>
        <div class="trace"><div class="spark-label">Wind, last ${s.recent.length} messages</div>${
          sparkline(s.recent, 336, 36, true) || '<div class="trace-empty">No messages yet</div>'}</div>
        <div class="chips">
          ${chip(ok ? "check" : "off", ok ? `Sending, ${s.age}` : `Last message ${s.age}`, !ok)}
          ${s.battery === null ? "" : chip("battery", `${fmt(s.battery, 2)} V`, s.low_battery)}
        </div>
      </div>
    </div>
    <div class="foot">
      <button class="cta" type="button">Open analysis<span class="knob">${svg(ICON.chart, 18)}</span></button>
    </div>`;
}

// The sensor on the map is Bise, the mascot: a small gust of wind with eyes. It reacts to that sensor's wind.
// No reading: asleep. Calm air (below 0.3 m/s): awake and upright. More wind: it leans further and its speed
// lines stream past faster.
function mascotHTML(speed) {
  const asleep = speed == null;
  const windy = !asleep && speed >= 0.3;
  const lean = windy ? Math.min(16, 3 + speed * 3).toFixed(1) : 0;
  const stream = windy ? Math.min(2.2, Math.max(0.35, 1.6 / speed)).toFixed(2) : 0;
  const eyes = asleep
    ? '<path class="shut" d="M25 28.3h4M32.5 28.3h4" fill="none" stroke-width="1.8" stroke-linecap="round"/>'
    : '<g class="eyes"><ellipse cx="27" cy="27.5" rx="1.9" ry="2.7"/><ellipse cx="34.5" cy="27.5" rx="1.9" ry="2.7"/></g>';
  return `<svg class="bise${windy ? " windy" : ""}${asleep ? " asleep" : ""}" style="--lean:${lean}deg;--stream:${stream}s" ` +
    `width="40" height="40" viewBox="0 0 52 52" aria-hidden="true">` +
    `<g class="streaks" fill="none" stroke-width="2" stroke-linecap="round"><path d="M3 21h12"/><path d="M1 28h13"/><path d="M5 35h11"/></g>` +
    `<g class="gust"><path class="curl" d="M31 15c2.2-4.6 9-2.6 7.2 1.6-1 2.3-3.9 1.8-3.8-.2" fill="none" stroke-width="2.2" stroke-linecap="round"/>` +
    `<ellipse class="puff" cx="30.5" cy="28.5" rx="12" ry="11"/>${eyes}</g>` +
    `<g class="sweat"><path d="M44 19c1.6 2.3 1.6 3.900 0 4.400-1.600-.5-1.600-2.100 0-4.400z"/>` +
    `<path d="M17.5 24c1.300 1.900 1.300 3.200 0 3.600-1.300-.4-1.300-1.700 0-3.600z"/></g></svg>`;
}

function pinHTML(s) {
  const arrow = s.now?.dir != null
    ? `<span class="arr" style="transform:rotate(${(s.now.dir + 180) % 360}deg)">${svg(ICON.arrow, 15)}</span>` : "";
  return `<span class="cap">${arrow}<span>${esc(s.now?.verdict ?? "No reading")}<span class="unit">${
    s.now ? `${fmt(s.now.speed)} m/s, ${signed(s.now.warmer)} °C` : esc(s.name)}</span></span></span><span class="stem"></span><span class="base">${mascotHTML(s.now?.speed)}<i class="batt" aria-hidden="true"></i><i class="phew" aria-hidden="true">phew</i></span>`;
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
    <div class="zoom"><button type="button" data-z="1" aria-label="Zoom in">${svg(ICON.plus, 18)}</button>
      <button type="button" data-z="-1" aria-label="Zoom out">${svg(ICON.minus, 18)}</button></div>
    <div class="loading" role="status"><div class="flyer">${mascotHTML(3)}</div><p>Bise is fetching the map</p></div>
    <button type="button" class="exit" aria-label="Leave the presentation view (Esc)" title="Leave (Esc)">${svg(ICON.close, 22)}</button>
    <p class="hint" aria-hidden="true">Press Esc or × to leave</p>`;

  const { default: maplibregl } = await import(MAPLIBRE);
  const app = { component, data: null, selected: null, markers: {}, html: "" };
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
  // Bise blows across the hero until the aerial photo is there
  const loading = hero.querySelector(".loading");
  const done = () => { loading.classList.add("gone"); setTimeout(() => loading.remove(), 600); };
  map.once("idle", done);
  setTimeout(done, 12000);                 // never in the way for long, even without network
  // Until the user moves the map, keep all sensors in view whenever the map changes size
  // (the page layout settles after the first draw, and phones switch the layout).
  app.autoFit = true;
  map.on("movestart", (e) => { if (e.originalEvent) app.autoFit = false; });
  new ResizeObserver(() => { map.resize(); if (app.autoFit) fitAll(app); }).observe(hero.querySelector(".map"));
  app.hero = hero;
  window.addEventListener("resize", () => fitScreen(app));
  app.map = map;
  app.lib = maplibregl;

  // presentation view: the × button and Esc leave it
  app.leave = () => {
    if (!app.full) return;
    app.intro?.cancel();
    app.leftAt = app.data?.intro;          // ignore a late refresh that still says "present"
    setFull(app, false);
    app.component.setTriggerValue("exit", true);
  };
  hero.querySelector(".exit").addEventListener("click", app.leave);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && app.full) { e.preventDefault(); app.leave(); } });

  hero.querySelectorAll(".zoom button").forEach((b) =>
    b.addEventListener("click", () => map.easeTo({ zoom: map.getZoom() + Number(b.dataset.z), duration: 250 })));

  app.select = (id) => {
    app.selected = id;
    render(app);
    const s = app.data.sensors.find((x) => x.id === id);
    if (s) map.easeTo({ center: [s.lon, s.lat], offset: narrow(app) ? [0, 40] : [190 * app.k, 40], duration: 450 });
  };
  return app;
}

// On phones and tablets the card sits under the map instead of over it (see the media query in hero.css).
const narrow = (app) => window.innerWidth <= 1000;

// Fit the hero to the screen: its height follows the window, and on a small laptop the card, the pins and
// the zoom buttons shrink together (CSS zoom, --k) so the page is not cramped. 1440 x 900 gives k = 1.
const clamp = (lo, v, hi) => Math.min(hi, Math.max(lo, v));
function fitScreen(app) {
  const full = app.full;                   // presentation view: the whole window, everything a fifth larger
  const small = narrow(app) && !full;
  const h = full ? window.innerHeight : clamp(400, window.innerHeight - 205, 1000);
  app.k = small ? 1 : clamp(0.6, Math.min(h / 695, window.innerWidth / 1440) * (full ? 1.18 : 1), 1.45);
  app.hero.style.setProperty("--k", app.k.toFixed(3));
  app.hero.style.height = small ? "" : `${h}px`;
  app.map.resize();
  if (app.autoFit) fitAll(app);
}

function fitAll(app) {
  const s = app.data?.sensors ?? [];
  if (!s.length) return;
  const b = new app.lib.LngLatBounds();
  s.forEach((x) => b.extend([x.lon, x.lat]));
  const k = app.k ?? 1;
  const pad = narrow(app) ? { top: 90, bottom: 40, left: 105, right: 90 }
    : { top: 120 * k, bottom: 110 * k, left: 120 + 380 * k, right: 110 * k };
  app.map.fitBounds(b, { padding: pad, maxZoom: 17.2, duration: 0 });
}

// The presentation view: the map fills the window, above the rail and everything else.
function setFull(app, on) {
  if (app.full === on) return;
  app.full = on;
  const host = app.root.host || app.root;
  host.classList.toggle("full", on);
  app.hero.classList.toggle("full", on);
  document.documentElement.style.overflow = on ? "hidden" : "";
  if (on) app.map.cooperativeGestures.disable(); else app.map.cooperativeGestures.enable();   // scroll zooms
  app.autoFit = true;                      // show every sensor again in the new size
  fitScreen(app);
}

function render(app) {
  const { data, map, lib } = app;
  const hero = app.root.querySelector(".hero");
  const sensors = data.sensors;
  const want = Boolean(data.present) && app.leftAt !== data.intro;
  if (want !== Boolean(app.full)) {
    setFull(app, want);
    const played = sessionStorage.getItem("uwsn-intro");
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (want && data.intro && String(data.intro) !== played && !still && typeof playIntro === "function") {
      sessionStorage.setItem("uwsn-intro", String(data.intro));
      hero.classList.add("waiting");       // the hint waits until the intro has gone
      app.intro = playIntro({ dark: Boolean(data.dark), onDone: () => { app.intro = null; hero.classList.remove("waiting"); } });
    }
  }
  if (!sensors.find((s) => s.id === app.selected)) app.selected = sensors[0]?.id;
  const sel = sensors.find((s) => s.id === app.selected);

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
    mk.setLngLat([s.lon, s.lat]);   // follow a sensor that was moved (register_sensors.py) without reloading
    const el = mk.getElement();
    // classList, not className: MapLibre keeps its own maplibregl-marker class on this element
    el.classList.toggle("on", s.id === app.selected);
    el.classList.toggle("off", !s.now);
    el.classList.toggle("hot", isHotStill(s));
    el.classList.toggle("tired", Boolean(s.low_battery));
    app.wasHot ??= {};
    if (app.wasHot[s.id] && !isHotStill(s) && s.now) {       // the heat is gone: "phew"
      el.classList.add("relief");
      setTimeout(() => el.classList.remove("relief"), 3200);
    }
    app.wasHot[s.id] = isHotStill(s);
    el.setAttribute("aria-label", `${s.name}: open its card`);
    const pin = pinHTML(s);
    if (el.__pin !== pin) {          // redraw only on change, so the rotor does not restart at every refresh
      el.__pin = pin;
      el.innerHTML = pin;
    }
    el.style.zIndex = s.id === app.selected ? 2 : 1;
    // a new message from this sensor: a ring spreads from its pin and the mascot hops
    app.seen ??= {};
    if (app.seen[s.id] !== undefined && s.last_ts !== null && s.last_ts !== app.seen[s.id]) {
      el.classList.remove("ping");
      void el.offsetWidth;                 // restart the animation
      el.classList.add("ping");
      setTimeout(() => el.classList.remove("ping"), 1800);
    }
    app.seen[s.id] = s.last_ts;
  }

  const html = cardHTML(sel);
  if (html !== app.html) {       // redraw only when something changed, so a refresh never makes the card jump
    const card = hero.querySelector(".card");
    if (!card) return;           // the page was left while the map was still loading
    const top = card.dataset.id === sel.id ? card.querySelector(".card-scroll").scrollTop : 0;
    app.html = html;
    card.dataset.id = sel.id;
    card.innerHTML = html;
    card.querySelector(".card-scroll").scrollTop = top;
    card.querySelector(".cta").addEventListener("click", () => app.component.setTriggerValue("open", sel.id));
  }
}

export default function (component) {
  const { data, parentElement } = component;
  (parentElement.host || parentElement).classList.toggle("dark", Boolean(data?.dark));   // dark theme (common.is_dark)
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
      // start on the spot that is hot and still most often
      app.selected = [...data.sensors].sort((a, b) => (b.share.all ?? -1) - (a.share.all ?? -1))[0].id;
      fitScreen(app);
    }
    render(app);
  });
}
