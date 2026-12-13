// The Live page's table (Streamlit custom component v2). data = {columns, rows: [{id, cells}]}.
// Rows not seen before flash orange; the newest arrivals keep an orange frame until newer ones come.
// The first render marks nothing: everything on screen then is already "seen".

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

export default function (component) {
  const { data, parentElement } = component;
  (parentElement.host || parentElement).classList.toggle("dark", Boolean(data?.dark));   // dark theme (common.is_dark)
  const wrap = parentElement.querySelector(".wrap");
  if (!data || !wrap) return;
  const state = wrap.__state || (wrap.__state = { seen: null, fresh: new Set(), head: "" });

  const head = data.columns.map((c) =>
    `<th${c.num ? ' class="num"' : ""}${c.help ? ` title="${esc(c.help)}"` : ""}>${esc(c.label)}</th>`).join("");
  if (head !== state.head) {
    wrap.querySelector("thead").innerHTML = `<tr>${head}</tr>`;
    state.head = head;
  }

  const ids = data.rows.map((r) => r.id);
  let arriving = new Set();
  if (state.seen) {
    arriving = new Set(ids.filter((id) => !state.seen.has(id)));
    if (arriving.size) state.fresh = arriving;            // the frame moves to the newest arrivals
  }
  state.seen = new Set(ids);

  const last = data.columns.length - 1;
  wrap.querySelector("tbody").innerHTML = data.rows.map((r) => {
    const cls = [state.fresh.has(r.id) ? "new" : "", arriving.has(r.id) ? "arrive" : ""].join(" ").trim();
    const cells = r.cells.map((v, i) => {
      const c = [data.columns[i].num ? "num" : "", i === last && v ? "problem" : ""].join(" ").trim();
      return `<td${c ? ` class="${c}"` : ""}>${esc(v)}</td>`;
    }).join("");
    return `<tr${cls ? ` class="${cls}"` : ""}>${cells}</tr>`;
  }).join("");
}
