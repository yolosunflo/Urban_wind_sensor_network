// Presentation intro, played once when the presentation view opens.
// Wind sweeps in from the left and flows into a stippled city while the view rises above the roofs,
// "Campus wind" appears, then the picture dissolves dot by dot into the full-screen map underneath.
// Drawn on a low-resolution canvas with stochastic dithering (every cell is one grain), in the
// dashboard's own colours. Any click or key skips to the map; Esc is handled by the hero (it leaves).
const INTRO_MS = 4900;          // whole intro, dissolve included
const INTRO_REVEAL_MS = 3950;   // the dissolve into the map starts here
const INTRO_CELL = 3;           // CSS pixels per grain

function introPalette(dark) {
  // [r, g, b]: background, sky grain, far buildings, near buildings, wind, wind core, lit window, title
  return dark
    ? { bg: [17, 13, 10], sky: [52, 36, 26], far: [58, 44, 35], near: [118, 88, 68],
        wind: [249, 123, 43], core: [255, 205, 150], lit: [255, 170, 90], ink: [245, 237, 230] }
    : { bg: [251, 243, 234], sky: [244, 196, 160], far: [236, 206, 182], near: [176, 124, 92],
        wind: [232, 89, 12], core: [255, 160, 80], lit: [255, 226, 200], ink: [31, 26, 23] };
}

function introRandom(seed) {          // mulberry32: the same city every time
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const introSmooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// Four rows of buildings, far to near. Each row is a list of columns over u = -1.5 ... 2.5 so the
// camera can zoom and drift without running out of city.
function introCity(rand) {
  const COLS = 2400, U0 = -1.5, U1 = 2.5;
  const rows = [
    { base: 0.62, lo: 0.05, hi: 0.13, dens: 0.34 },
    { base: 0.72, lo: 0.06, hi: 0.16, dens: 0.42 },
    { base: 0.84, lo: 0.07, hi: 0.19, dens: 0.52 },
    { base: 0.99, lo: 0.08, hi: 0.22, dens: 0.66 },
  ];
  for (const [j, row] of rows.entries()) {
    row.h = new Float32Array(COLS);
    row.x0 = new Float32Array(COLS);
    row.id = new Int32Array(COLS);
    let x = U0, id = 0;
    while (x < U1) {
      const w = (0.022 + rand() * 0.05) * (1 + j * 0.25);
      let h = row.lo + rand() * (row.hi - row.lo);
      if (rand() < 0.12) h *= 1.55;                       // now and then a tower
      const c0 = Math.floor(((x - U0) / (U1 - U0)) * COLS);
      const c1 = Math.min(COLS, Math.floor(((x + w - U0) / (U1 - U0)) * COLS));
      for (let c = Math.max(0, c0); c < c1; c++) { row.h[c] = h; row.x0[c] = x; row.id[c] = ++id; }
      x += w + rand() * 0.006 * (j + 1);                  // narrow streets between the blocks
    }
  }
  return { rows, COLS, U0, U1 };
}

function introWind(rand) {
  return Array.from({ length: 10 }, (_, k) => ({
    c: 0.1 + (k / 9) * 0.62 + (rand() - 0.5) * 0.05,     // height of the stream
    a: 0.015 + rand() * 0.045,                            // how much it waves
    f: 0.5 + rand() * 1.2,
    p: rand(),
    w: 0.004 + rand() * 0.009,                            // thickness
    q: 5 + rand() * 9,                                    // gusts along the stream
    s: 1.1 + rand() * 1.2,                                // gust speed
    d: 0.06 + rand() * 0.16,                              // how far it dips into the streets on the right
  }));
}

function playIntro({ dark = false, onDone = () => {} } = {}) {
  const W = Math.ceil(window.innerWidth / INTRO_CELL), H = Math.ceil(window.innerHeight / INTRO_CELL);
  const canvas = document.createElement("canvas");
  canvas.width = W; canvas.height = H;
  canvas.setAttribute("aria-hidden", "true");
  canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;z-index:2147483000;" +
    "image-rendering:pixelated;cursor:pointer;";
  document.body.appendChild(canvas);
  const ctx = canvas.getContext("2d");
  const img = ctx.createImageData(W, H);
  const px = new Uint32Array(img.data.buffer);
  const pack = ([r, g, b]) => (255 << 24) | (b << 16) | (g << 8) | r;
  const P = introPalette(dark);
  const C = Object.fromEntries(Object.entries(P).map(([k, v]) => [k, pack(v)]));
  const far = P.far, near = P.near;
  const rowColour = [0, 1, 2, 3].map((j) => pack(far.map((v, i) => Math.round(v + (near[i] - v) * (j / 3)))));

  const rand = introRandom(406);
  const city = introCity(rand);
  const wind = introWind(rand);
  const N = W * H;
  const grain = new Float32Array(N);                       // one fixed threshold per grain
  for (let i = 0; i < N; i++) grain[i] = rand();
  const order = new Float32Array(N);                       // dissolve order: from the centre outwards, with grain
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const dx = (x / W - 0.5) * (W / H), dy = y / H - 0.45;
    order[y * W + x] = Math.min(1, Math.hypot(dx, dy) * 0.75) * 0.55 + grain[y * W + x] * 0.45;
  }

  // the title as a mask, with a halo that keeps it readable over buildings and wind
  const t = document.createElement("canvas");
  t.width = W; t.height = H;
  const tc = t.getContext("2d");
  const big = Math.round(Math.min(H * 0.15, W * 0.11));
  const small = Math.max(7, Math.round(big * 0.22));
  const font = '-apple-system, BlinkMacSystemFont, "SF Pro Display", Inter, "Helvetica Neue", Arial, sans-serif';
  tc.textAlign = "center"; tc.textBaseline = "middle"; tc.lineJoin = "round";
  tc.font = `700 ${big}px ${font}`;
  tc.strokeStyle = "#f00"; tc.lineWidth = Math.max(4, big * 0.28);
  tc.strokeText("Campus wind", W / 2, H * 0.4);
  tc.font = `500 ${small}px ${font}`; tc.lineWidth = Math.max(3, small * 0.6);
  tc.strokeText("Wind sensors across the EPFL campus", W / 2, H * 0.4 + big * 0.82);
  tc.fillStyle = "#0f0";
  tc.font = `700 ${big}px ${font}`; tc.fillText("Campus wind", W / 2, H * 0.4);
  tc.font = `500 ${small}px ${font}`; tc.fillText("Wind sensors across the EPFL campus", W / 2, H * 0.4 + big * 0.82);
  const td = tc.getImageData(0, 0, W, H).data;
  const textMask = new Uint8Array(N), haloMask = new Uint8Array(N);
  for (let i = 0; i < N; i++) { textMask[i] = td[i * 4 + 1] > 110 ? 1 : 0; haloMask[i] = td[i * 4] > 60 || textMask[i] ? 1 : 0; }

  // per frame and per column: where each row of buildings starts and ends, and where each wind stream is
  const top = [0, 1, 2, 3].map(() => new Float32Array(W));
  const ground = [0, 1, 2, 3].map(() => new Float32Array(W));
  const winLit = [0, 1, 2, 3].map(() => new Float32Array(W));
  const winU = [0, 1, 2, 3].map(() => new Float32Array(W));
  const zoom = new Float32Array(4);
  const wy = wind.map(() => new Float32Array(W)), wg = wind.map(() => new Float32Array(W));

  let start = performance.now(), raf = 0, finished = false;
  const skip = () => { const now = performance.now(); if (now - start < INTRO_REVEAL_MS) start = now - INTRO_REVEAL_MS; };
  const onKey = (e) => { if (e.key !== "Escape") skip(); };
  canvas.addEventListener("click", skip);
  window.addEventListener("keydown", onKey);
  const finish = () => {
    if (finished) return;
    finished = true;
    cancelAnimationFrame(raf);
    window.removeEventListener("keydown", onKey);
    canvas.remove();
    onDone();
  };

  function frame(now) {
    const ms = now - start, s = ms / 1000;
    if (ms >= INTRO_MS) { finish(); return; }
    const cam = introSmooth(0.35, 3.1, s);                  // 0: in the street, 1: above the roofs
    const front = -0.15 + s * 0.85;                        // the wind arrives from the left
    const title = introSmooth(2.55, 3.25, s);
    const appear = introSmooth(0, 0.3, s);                 // the picture forms grain by grain
    const reveal = introSmooth(INTRO_REVEAL_MS / 1000, INTRO_MS / 1000 - 0.05, s) * 1.02;
    const shimmer = (Math.random() * N) | 0;               // the grain moves a little every frame

    for (let j = 0; j < 4; j++) {
      const row = city.rows[j];
      const z = 1 + (1 - cam) * (0.5 + 0.85 * j);          // near rows tower over the camera at first
      zoom[j] = z;
      const drift = s * 0.012 * (j + 1);                   // the camera moves along with the wind
      const g = row.base + (1 - cam) * 0.04 * j;
      const hz = Math.pow(z, 1.35);
      for (let x = 0; x < W; x++) {
        const u = 0.5 + ((x + 0.5) / W - 0.5) / z + drift;
        const c = Math.floor(((u - city.U0) / (city.U1 - city.U0)) * city.COLS);
        const h = c >= 0 && c < city.COLS ? row.h[c] : 0;
        ground[j][x] = g;
        top[j][x] = h ? g - h * hz : 2;
        winU[j][x] = h ? (u - row.x0[c]) : 0;
        winLit[j][x] = h ? row.id[c] : 0;
      }
    }
    for (const [k, w] of wind.entries()) {
      for (let x = 0; x < W; x++) {
        const u = (x + 0.5) / W;
        const dip = w.d * introSmooth(0.35, 1.05, u) * (0.4 + 0.6 * cam);
        wy[k][x] = w.c + w.a * Math.sin(6.2832 * (w.f * u + w.p + s * 0.15)) + dip;
        const gust = 0.5 + 0.5 * Math.sin(6.2832 * (w.q * u - w.s * s));
        const arrived = Math.min(1, Math.max(0, (front - u) / 0.18));
        wg[k][x] = (0.3 + 0.7 * gust * gust) * arrived;
      }
    }
    const thick = 1 + (1 - cam) * 1.6;

    for (let y = 0; y < H; y++) {
      const v = (y + 0.5) / H;
      const skyDens = 0.05 + 0.13 * v * v;
      for (let x = 0; x < W; x++) {
        const i = y * W + x;
        if (reveal > 0 && order[i] < reveal) { px[i] = 0; continue; }   // dissolved: the map shows through
        if (appear < 1 && grain[i] > appear) { px[i] = 0; continue; }
        const r = grain[(i + shimmer) % N];
        let col = C.bg;

        if (title > 0 && haloMask[i] && grain[i] < title) {
          col = textMask[i] ? C.ink : C.bg;
          px[i] = col; continue;
        }
        // near row first, then the wind, then the rows behind it, then the sky
        let hit = false;
        for (let j = 3; j >= 0 && !hit; j--) {
          if (j === 2) {
            let wsum = 0;
            for (let k = 0; k < wind.length; k++) {
              const d = (v - wy[k][x]) / (wind[k].w * thick);
              if (d > -2.2 && d < 2.2) wsum += (1 - d * d / 4.84) * wg[k][x];
            }
            if (wsum > 0.02 && r < Math.min(1, wsum)) { col = wsum > 0.85 && r < 0.5 ? C.core : C.wind; hit = true; break; }
          }
          if (v >= top[j][x] && v <= ground[j][x]) {
            const row = city.rows[j];
            let dens = row.dens;
            if (j >= 2) {          // windows: a lighter grid on the nearer facades
              const z = zoom[j];
              const fx = (winU[j][x] * 60) % 1, fy = (((ground[j][x] - v) / z) * 42) % 1;
              if (fx > 0.32 && fx < 0.68 && fy > 0.3 && fy < 0.66) {
                const lit = ((winLit[j][x] * 7919 + Math.floor(((ground[j][x] - v) / z) * 42) * 104729) % 7) === 0;
                if (lit && dark) { col = C.lit; hit = true; break; }
                dens *= 0.4;
              }
            }
            if (r < dens) col = rowColour[j];
            hit = true;
          }
        }
        if (!hit && r < skyDens) col = C.sky;
        px[i] = col;
      }
    }
    ctx.putImageData(img, 0, 0);
    raf = requestAnimationFrame(frame);
  }
  raf = requestAnimationFrame(frame);
  return { cancel: finish };
}
