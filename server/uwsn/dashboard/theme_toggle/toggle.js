// The light / dark toggle: a frosted glass pill with a sun and a moon, and a glossy glass lens that slides
// between them. As it slides it stretches, and the icon inside turns from sun to eclipse to moon. Then the
// new theme spreads from the toggle over the page in a circle, the choice is saved, and the page reloads,
// because Streamlit applies its theme on load (key: stActiveTheme-<path>-v2, value "Light" or "Dark").

const ICON = `<svg viewBox="0 0 24 24" aria-hidden="true" class="orb">
  <defs><mask id="bite"><rect width="24" height="24" fill="#fff"/><circle class="bite" cx="17" cy="7" r="6.2" fill="#000"/></mask></defs>
  <g class="rays" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
    <path d="M12 2.2v2.4M12 19.4v2.4M2.2 12h2.4M19.4 12h2.4M5.1 5.1l1.7 1.7M17.2 17.2l1.7 1.7M5.1 18.9l1.7-1.7M17.2 6.8l1.7-1.7"/></g>
  <circle class="core" cx="12" cy="12" r="5" fill="currentColor" mask="url(#bite)"/>
  <circle class="ring" cx="12" cy="12" r="6.4" fill="none" stroke="currentColor" stroke-width="1.4"/></svg>`;
const SUN = `<svg viewBox="0 0 24 24" aria-hidden="true"><g stroke="currentColor" stroke-width="1.6" stroke-linecap="round" fill="none">
  <circle cx="12" cy="12" r="3.6"/><path d="M12 3.5v2M12 18.5v2M3.5 12h2M18.5 12h2M6 6l1.4 1.4M16.6 16.6 18 18M6 18l1.4-1.4M16.6 7.4 18 6"/></g></svg>`;
const MOON = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19.5 14.6A7.6 7.6 0 0 1 9.4 4.5a7.6 7.6 0 1 0 10.1 10.1z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>`;

const KEY = (path) => `stActiveTheme-${path}-v2`;
const calm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function shownDark() {
  // what Streamlit is showing: its text colour is light on the dark theme
  const c = getComputedStyle(document.body).color.match(/\d+/g)?.map(Number) || [0, 0, 0];
  return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255 > 0.5;
}

function save(dark, paths) {
  const value = JSON.stringify(dark ? "Dark" : "Light");
  for (const p of new Set([...(paths || []), window.location.pathname])) {
    try { localStorage.setItem(KEY(p), value); } catch { /* private mode: the theme only lasts this load */ }
  }
}

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  const btn = parentElement.querySelector(".toggle");
  const host = parentElement.host || parentElement;
  const dark = shownDark();
  host.classList.toggle("dark", dark);
  if (Boolean(data?.dark) !== dark && btn.dataset.told !== String(dark)) {
    btn.dataset.told = String(dark);                    // tell Python once, so the charts match
    setTriggerValue("dark", dark);
  }
  btn.__paths = data?.paths || [];
  if (btn.dataset.wired) return;
  btn.dataset.wired = "1";
  btn.innerHTML = `<span class="track"><span class="side sun">${SUN}</span><span class="side moon">${MOON}</span></span>
    <span class="knob"><span class="glint"></span>${ICON}</span>`;
  btn.setAttribute("aria-checked", String(dark));
  btn.setAttribute("aria-label", "Dark mode");
  btn.title = dark ? "Switch to light mode" : "Switch to dark mode";
  const veil = document.createElement("div");
  veil.className = "veil";
  parentElement.appendChild(veil);

  btn.addEventListener("click", () => {
    if (btn.dataset.busy) return;
    btn.dataset.busy = "1";
    const next = !host.classList.contains("dark");
    btn.setAttribute("aria-checked", String(next));
    btn.classList.add("moving");
    host.classList.toggle("dark", next);
    save(next, btn.__paths);
    const r = btn.getBoundingClientRect();
    veil.style.setProperty("--x", `${r.left + r.width / 2}px`);
    veil.style.setProperty("--y", `${r.top + r.height / 2}px`);
    veil.classList.toggle("to-dark", next);
    const slide = calm() ? 0 : 520;
    setTimeout(() => veil.classList.add("open"), slide);
    setTimeout(() => window.location.reload(), slide + (calm() ? 60 : 560));
  });
}
