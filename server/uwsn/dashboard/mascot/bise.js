// Bise, the mascot, as the logo of the icon rail (Streamlit custom component v2).
// data.night = true: Bise sleeps under a moon. A click opens a small chat next to Bise:
// three predefined questions (data.qa = [{q, a}]), answered from the latest readings, which Python
// works out and refreshes every few seconds, so an answer shows at once (after a short "thinking").
// With data.llm set (a Swiss AI key is configured), a box to type any question: it goes to Python as
// the trigger "ask" = {id, q}; the model's answer comes back as data.reply = {id, text, ok}.

const PUFF = '<path d="M31 15c2.2-4.6 9-2.6 7.2 1.6-1 2.3-3.9 1.8-3.8-.2" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/>' +
  '<ellipse cx="30.5" cy="28.5" rx="12" ry="11" fill="#fff"/>';

function draw(night) {
  if (night) {
    return `<svg viewBox="0 0 52 52" aria-hidden="true">
      <path d="M13 9.5a6 6 0 1 0 6.4 8.2 5 5 0 0 1-6.4-8.2z" fill="#ffd9b8"/>
      <text class="zz" x="41" y="15">z</text><text class="zz b" x="45" y="10">z</text>
      <g class="gust">${PUFF}<path d="M25 28.3h4M32.5 28.3h4" fill="none" stroke="#1f1a17" stroke-width="1.8" stroke-linecap="round"/></g></svg>`;
  }
  return `<svg viewBox="0 0 52 52" aria-hidden="true">
    <g class="streaks" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" opacity="0.85">
      <path d="M3 21h12"/><path d="M1 28h13"/><path d="M5 35h11"/></g>
    <g class="gust">${PUFF}<g class="eyes" fill="#1f1a17"><ellipse cx="27" cy="27.5" rx="1.9" ry="2.7"/><ellipse cx="34.5" cy="27.5" rx="1.9" ry="2.7"/></g></g></svg>`;
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const calm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function chatShell() {
  const chat = document.createElement("div");
  chat.className = "chat";
  chat.hidden = true;
  chat.setAttribute("role", "dialog");
  chat.setAttribute("aria-label", "Ask Bise about the wind");
  chat.innerHTML = `
    <div class="top"><span class="who">Bise</span><span class="sub"></span>
      <button class="x" type="button" aria-label="Close">×</button></div>
    <div class="log" aria-live="polite"></div>
    <div class="qs"></div>
    <p class="off" hidden>Free questions are off on this computer. To switch them on, run
      <code>python scripts/set_swissai_key.py</code> in the <code>server</code> folder and paste the team key
      Albert shared in the team chat. The three questions above always work.</p>
    <form class="ask" hidden>
      <input type="text" maxlength="500" autocomplete="off" placeholder="Ask Bise anything about the wind…" aria-label="Your question for Bise">
      <button type="submit" aria-label="Send">↑</button>
    </form>`;
  return chat;
}

function place(chat, logo) {
  const r = logo.getBoundingClientRect();
  const w = Math.min(340, window.innerWidth - r.right - 28);
  if (w < 240) {                                         // narrow screen: under Bise instead
    chat.style.cssText = `left:12px;right:12px;top:${r.bottom + 12}px;width:auto`;
    chat.classList.add("below");
  } else {
    chat.style.cssText = `left:${r.right + 16}px;top:${Math.max(12, r.top - 6)}px;width:${w}px`;
    chat.classList.remove("below");
  }
}

function say(log, text, who) {
  const b = document.createElement("div");
  b.className = `msg ${who}`;
  log.appendChild(b);
  if (who === "me" || calm()) b.textContent = text;
  else {                                                 // Bise "types" its answer
    let i = 0;
    const step = () => { i = Math.min(text.length, i + 3); b.textContent = text.slice(0, i);
      log.scrollTop = log.scrollHeight; if (i < text.length) setTimeout(step, 14); };
    step();
  }
  log.scrollTop = log.scrollHeight;
  return b;
}

function thinking(log) {
  const dots = document.createElement("div");
  dots.className = "msg bise typing";
  dots.setAttribute("aria-label", "Bise is thinking");
  dots.innerHTML = "<i></i><i></i><i></i>";
  log.appendChild(dots);
  log.scrollTop = log.scrollHeight;
  return dots;
}

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  (parentElement.host || parentElement).classList.toggle("dark", Boolean(data?.dark));   // dark theme (common.is_dark)
  const logo = parentElement.querySelector(".bise-logo");
  const night = Boolean(data?.night);
  logo.classList.toggle("night", night);
  logo.title = night ? "Bise is asleep. Click to ask it about the wind." : "Bise, named after the north wind of Lake Geneva. Click to ask it about the wind.";
  logo.setAttribute("aria-label", "Bise, the campus wind mascot. Press to ask it about the data.");
  if (logo.dataset.night !== String(night)) {
    logo.dataset.night = String(night);
    logo.innerHTML = draw(night);
  }

  let chat = parentElement.querySelector(".chat");
  if (!chat) { chat = chatShell(); parentElement.appendChild(chat); }
  chat.__qa = data?.qa || [];
  const qs = chat.querySelector(".qs");
  const qText = chat.__qa.map((x) => x.q).join("|");
  if (qs.dataset.q !== qText) {
    qs.dataset.q = qText;
    qs.innerHTML = chat.__qa.map((x, i) => `<button type="button" class="q" data-i="${i}">${esc(x.q)}</button>`).join("");
  }

  const form = chat.querySelector(".ask");
  form.hidden = !data?.llm;
  chat.querySelector(".off").hidden = Boolean(data?.llm);
  chat.querySelector(".sub").textContent = (data?.newest ? `readings of ${data.newest}` : "no readings yet")
    + (data?.llm ? ` · ${data.llm}` : "");
  chat.__send = (id, q) => setTriggerValue("ask", { id, q });
  const reply = data?.reply;
  if (reply && chat.__pending === reply.id) {               // the model's answer has arrived
    chat.__pending = null;
    chat.__dots?.remove();
    const b = say(chat.querySelector(".log"), reply.text, "bise");
    if (!reply.ok) b.classList.add("oops");
    chat.__done?.();
  }

  if (logo.dataset.wired) return;
  logo.dataset.wired = "1";

  // "Ask me" next to Bise until it has been pressed once in this browser tab
  const ASKED = "uwsn-bise-asked";
  const seen = () => { try { return sessionStorage.getItem(ASKED) === "1"; } catch { return false; } };
  const nudge = document.createElement("div");
  nudge.className = "nudge";
  nudge.textContent = "Ask me about the wind";
  nudge.setAttribute("aria-hidden", "true");
  nudge.hidden = seen();
  parentElement.appendChild(nudge);
  const placeNudge = () => {
    const r = logo.getBoundingClientRect();
    const below = window.innerWidth <= 760;            // the rail is a row on top: say it underneath
    nudge.classList.toggle("below", below);
    nudge.style.left = `${below ? r.left : r.right + 12}px`;
    nudge.style.top = `${below ? r.bottom + 12 : r.top + r.height / 2}px`;
  };
  placeNudge();
  const dismissNudge = () => {
    try { sessionStorage.setItem(ASKED, "1"); } catch { /* private mode: it just comes back next time */ }
    nudge.hidden = true;
  };
  window.addEventListener("resize", placeNudge);
  window.addEventListener("scroll", placeNudge, true);
  const log = chat.querySelector(".log");
  let busy = false;

  const open = () => {
    place(chat, logo);
    chat.hidden = false;
    logo.setAttribute("aria-expanded", "true");
    if (!log.childElementCount) {
      say(log, night ? "Yawn… I was asleep, but I still have an eye on the sensors. What would you like to know?"
                     : "Hi, I'm Bise. I keep an eye on the campus wind. What would you like to know?", "bise");
    }
    (form.hidden ? chat.querySelector(".q") : form.querySelector("input"))?.focus({ preventScroll: true });
  };
  const close = () => { chat.hidden = true; logo.setAttribute("aria-expanded", "false"); };

  logo.setAttribute("aria-haspopup", "dialog");
  logo.addEventListener("click", () => {
    dismissNudge();
    logo.classList.remove("hop"); void logo.offsetWidth; logo.classList.add("hop");
    setTimeout(() => logo.classList.remove("hop"), 600);
    chat.hidden ? open() : close();
  });
  chat.querySelector(".x").addEventListener("click", () => { close(); logo.focus(); });
  qs.addEventListener("click", (e) => {
    const btn = e.target.closest(".q");
    if (!btn || busy) return;
    const item = chat.__qa[Number(btn.dataset.i)];              // the freshest answer, at the moment of asking
    if (!item) return;
    busy = true;
    qs.classList.add("busy");
    say(log, item.q, "me");
    const dots = thinking(log);
    setTimeout(() => {
      dots.remove();
      say(log, item.a, "bise");
      busy = false;
      qs.classList.remove("busy");
    }, calm() ? 0 : 700);
  });
  const input = form.querySelector("input");
  chat.__done = () => { busy = false; qs.classList.remove("busy"); form.classList.remove("busy"); input.focus(); };
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const q = input.value.trim();
    if (!q || busy) return;
    busy = true;
    qs.classList.add("busy");
    form.classList.add("busy");
    input.value = "";
    say(log, q, "me");
    chat.__dots = thinking(log);
    chat.__pending = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    chat.__send(chat.__pending, q);
    setTimeout(() => {                                        // never leave Bise thinking forever
      if (chat.__pending) { chat.__pending = null; chat.__dots?.remove();
        say(log, "That took too long, sorry. Try asking again.", "bise").classList.add("oops"); chat.__done(); }
    }, 60000);
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !chat.hidden) { close(); logo.focus(); } });
  document.addEventListener("pointerdown", (e) => {
    const path = e.composedPath();
    if (!chat.hidden && !path.includes(chat) && !path.includes(logo)) close();
  });
  window.addEventListener("resize", () => { if (!chat.hidden) place(chat, logo); });
}
