const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const KEY = "snaplink.mine";                      // links created in this browser: [{code, token}]
const mine = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; } };
const saveMine = a => localStorage.setItem(KEY, JSON.stringify(a));
const short = code => location.origin + "/" + code;
let sel = null;

$("host").textContent = location.host + "/";

async function api(path, opt = {}) {
  const res = await fetch("/api" + path, {method: opt.method || "GET",
    headers: {"Content-Type": "application/json", ...(opt.headers || {})},
    body: opt.body ? JSON.stringify(opt.body) : undefined});
  if (!res.ok) {
    let msg = "Something went wrong";
    try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : "Please check what you entered"; } catch (e) {}
    throw new Error(msg);
  }
  return res.status === 204 ? null : res.json();
}
const copy = async (text, btn) => {
  const old = btn.textContent;
  try { await navigator.clipboard.writeText(text); btn.textContent = "Copied"; } catch (e) { btn.textContent = "Press Ctrl+C"; }
  setTimeout(() => btn.textContent = old, 1500);
};

$("f").onsubmit = async ev => {
  ev.preventDefault(); $("err").textContent = "";
  try {
    const r = await api("/links", {method: "POST", body: {url: $("u").value, alias: $("a").value || null}});
    saveMine([{code: r.code, token: r.delete_token}, ...mine()]);
    $("u").value = ""; $("a").value = "";
    $("madeUrl").textContent = short(r.code); $("made").hidden = false;
    sel = r.code; await refresh();
  } catch (e) { $("err").textContent = e.message; }
};
$("copyMade").onclick = ev => copy($("madeUrl").textContent, ev.target);

async function refresh() {
  const list = mine();
  const rows = list.length ? await api("/mine?codes=" + list.map(l => l.code).join(",")) : [];
  const byCode = Object.fromEntries(rows.map(r => [r.code, r]));
  const shown = list.filter(l => byCode[l.code]);
  $("list").innerHTML = shown.length ? shown.map(l => { const r = byCode[l.code];
    return `<li class="${l.code === sel ? "sel" : ""}">
      <button class="m" data-sel="${esc(l.code)}"><b>${esc(short(l.code))}</b><span>${esc(r.url)}</span></button>
      <div class="n">${r.clicks}<small>clicks</small></div>
      <button class="ghost" data-copy="${esc(l.code)}">Copy</button>
      <button class="ghost" data-del="${esc(l.code)}" aria-label="Delete ${esc(l.code)}">Delete</button></li>`; }).join("")
    : `<p class="empty">Links you make here will show up in this list.</p>`;
  await detail();
}

async function detail() {
  const d = $("detail");
  if (!sel) { d.hidden = true; return; }
  try {
    const s = await api(`/links/${sel}/stats`);
    const max = Math.max(1, ...s.days.map(x => x.count));
    d.hidden = false;
    d.innerHTML = `<h2>${esc(short(s.code))}</h2><p class="small">${esc(s.url)}</p>
      <p><b>${s.total}</b> total clicks${s.last_click ? " · last " + esc(new Date(s.last_click + "Z").toLocaleString()) : ""}</p>
      <div class="bars" role="img" aria-label="Clicks per day, last seven days">${s.days.map(x =>
        `<div>${x.count}<i style="height:${(x.count / max * 80).toFixed(0)}%"></i>${esc(new Date(x.day + "T00:00").toLocaleDateString(undefined, {weekday: "short"}))}</div>`).join("")}</div>
      <p class="small">Top sources: ${s.referrers.length ? s.referrers.map(r => esc(r.source) + " (" + r.count + ")").join(", ") : "none yet"}</p>`;
  } catch (e) { d.hidden = true; }
}

document.addEventListener("click", async ev => {
  const b = ev.target.closest("button"); if (!b) return;
  if (b.dataset.sel) { sel = b.dataset.sel; await refresh(); }
  else if (b.dataset.copy) copy(short(b.dataset.copy), b);
  else if (b.dataset.del) {
    const l = mine().find(x => x.code === b.dataset.del);
    try { await api("/links/" + l.code, {method: "DELETE", headers: {"X-Delete-Token": l.token}}); } catch (e) {}
    saveMine(mine().filter(x => x.code !== l.code)); if (sel === l.code) sel = null; await refresh();
  }
});
refresh().catch(() => {});
