// A small Bise in the corner of a chart card (Streamlit custom component v2). It bobs, blinks and now and
// then waves to say "tap me". A tap opens a speech bubble: how to read the chart (data.how) and what it
// shows for the chosen sensors and period (data.now), typed out as if Bise were talking.

const FACE = `<svg viewBox="0 0 52 52" aria-hidden="true">
  <g class="streaks" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" opacity="0.85">
    <path d="M4 22h10"/><path d="M2 29h11"/></g>
  <g class="gust"><path d="M31 15c2.2-4.6 9-2.6 7.2 1.6-1 2.3-3.9 1.8-3.8-.2" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>
    <ellipse cx="30.5" cy="28.5" rx="12.5" ry="11.5" fill="#fff"/>
    <g class="eyes" fill="#1f1a17"><ellipse cx="26.8" cy="27.5" rx="2" ry="2.8"/><ellipse cx="34.4" cy="27.5" rx="2" ry="2.8"/></g>
    <path class="smile" d="M28 33q2.6 1.8 5.2 0" fill="none" stroke="#1f1a17" stroke-width="1.6" stroke-linecap="round"/></g></svg>`;

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const calm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function place(bubble, btn) {
  const r = btn.getBoundingClientRect();
  const w = Math.min(360, window.innerWidth - 24);
  bubble.style.width = `${w}px`;
  const left = Math.max(12, Math.min(r.right - w + 8, window.innerWidth - w - 12));
  bubble.style.left = `${left}px`;
  bubble.style.top = `${r.bottom + 12}px`;
  bubble.style.setProperty("--tail", `${r.left + r.width / 2 - left - 8}px`);
}

function typeOut(el, text) {
  if (calm()) { el.textContent = text; return; }
  el.textContent = "";
  const words = text.split(" ");
  let i = 0;
  clearInterval(el.__t);
  el.__t = setInterval(() => {
    el.textContent += (i ? " " : "") + words[i++];
    if (i >= words.length) clearInterval(el.__t);
  }, 38);
}

export default function (component) {
  const { data, parentElement } = component;
  (parentElement.host || parentElement).classList.toggle("dark", Boolean(data?.dark));   // dark theme (common.is_dark)
  const btn = parentElement.querySelector(".guide");
  let bubble = parentElement.querySelector(".bubble");
  if (!bubble) {
    btn.innerHTML = FACE + '<span class="hint">What does this show?</span>';
    bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.hidden = true;
    bubble.setAttribute("role", "dialog");
    bubble.innerHTML = `<div class="head"><span class="who">Bise</span><span class="title"></span>
      <button type="button" class="x" aria-label="Close">×</button></div>
      <p class="label">How to read it</p><p class="how"></p>
      <p class="label">What it shows now</p><p class="now"></p>`;
    parentElement.appendChild(bubble);
  }
  bubble.querySelector(".title").textContent = data?.title || "";
  btn.setAttribute("aria-label", `Ask Bise what the chart “${data?.title || ""}” shows`);
  bubble.__how = data?.how || "";
  bubble.__now = data?.now || "";
  if (!bubble.hidden) {                                  // the filter changed while it is open
    bubble.querySelector(".how").textContent = bubble.__how;
    bubble.querySelector(".now").textContent = bubble.__now;
  }
  if (btn.dataset.wired) return;
  btn.dataset.wired = "1";
  btn.setAttribute("aria-haspopup", "dialog");

  const open = () => {
    place(bubble, btn);
    bubble.hidden = false;
    btn.setAttribute("aria-expanded", "true");
    btn.classList.add("talking");
    bubble.querySelector(".how").textContent = bubble.__how;
    typeOut(bubble.querySelector(".now"), bubble.__now);
    bubble.querySelector(".x").focus({ preventScroll: true });
  };
  const close = () => {
    bubble.hidden = true;
    btn.setAttribute("aria-expanded", "false");
    btn.classList.remove("talking");
  };
  btn.addEventListener("click", () => {
    btn.classList.remove("hop"); void btn.offsetWidth; btn.classList.add("hop");
    bubble.hidden ? open() : close();
  });
  bubble.querySelector(".x").addEventListener("click", () => { close(); btn.focus(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !bubble.hidden) { close(); btn.focus(); } });
  document.addEventListener("pointerdown", (e) => {
    const path = e.composedPath();
    if (!bubble.hidden && !path.includes(bubble) && !path.includes(btn)) close();
  });
  const follow = () => { if (!bubble.hidden) place(bubble, btn); };
  window.addEventListener("resize", follow);
  window.addEventListener("scroll", follow, true);

  // now and then a little wave, so people notice they can tap
  if (!calm()) {
    const wave = () => {
      if (bubble.hidden && document.visibilityState === "visible") {
        btn.classList.add("wave");
        setTimeout(() => btn.classList.remove("wave"), 1400);
      }
      btn.__wave = setTimeout(wave, 9000 + Math.random() * 9000);
    };
    btn.__wave = setTimeout(wave, 1500 + Math.random() * 3000);
  }
}
