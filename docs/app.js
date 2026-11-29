const $ = (s) => document.querySelector(s);
const LABEL = { apto: "Apto", nao_apto: "Não apto", critico: "Crítico (tutela)", sem_dados: "Sem dados suficientes" };
const CAPAG_LETTER = { 100: "A+", 80: "A", 60: "B+", 40: "B", 20: "C", 0: "D" };
const UF_NAMES = { AC:"Acre",AL:"Alagoas",AM:"Amazonas",AP:"Amapá",BA:"Bahia",CE:"Ceará",DF:"Distrito Federal",ES:"Espírito Santo",GO:"Goiás",MA:"Maranhão",MG:"Minas Gerais",MS:"Mato Grosso do Sul",MT:"Mato Grosso",PA:"Pará",PB:"Paraíba",PE:"Pernambuco",PI:"Piauí",PR:"Paraná",RJ:"Rio de Janeiro",RN:"Rio Grande do Norte",RO:"Rondônia",RR:"Roraima",RS:"Rio Grande do Sul",SC:"Santa Catarina",SE:"Sergipe",SP:"São Paulo",TO:"Tocantins" };
const COLORS = { apto: "#1f9d55", nao_apto: "#e0a100", critico: "#d64545", sem_dados: "#9aa3ad" };
const fmt = (x, d = 1) => (x === null || x === undefined ? "–" : x.toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d }));

const state = { uf: "BR", q: "", vf: "", cut: 70, sort: "idx", dir: -1, limit: 100, sel: null };
let ALL = [], META = null, BYID = new Map(), map, layer, mapToken = 0;
const GEO = new Map();

const styleOf = (f) => {
  const m = BYID.get(f.properties.id), sel = f.properties.id === state.sel;
  return { weight: sel ? 3 : state.uf === "BR" ? 0.1 : 0.4, color: sel ? "#0f2747" : "#fff", fillOpacity: 0.85, fillColor: COLORS[m ? verdictOf(m) : "sem_dados"] };
};
const verdictOf = (m) => (m.idx === null ? "sem_dados" : m.idx < META.metodologia.critico_cutoff ? "critico" : m.idx < state.cut ? "nao_apto" : "apto");
const norm = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const keyVal = (m, k) => (k in m ? m[k] : m.raw[k]);

function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  if (p.get("uf")) state.uf = p.get("uf");
  if (p.get("m")) state.sel = p.get("m");
  if (p.get("corte")) state.cut = +p.get("corte");
}
function writeHash() {
  const p = new URLSearchParams({ uf: state.uf });
  if (state.sel) p.set("m", state.sel);
  if (state.cut !== META.metodologia.apto_cutoff) p.set("corte", state.cut);
  history.replaceState(null, "", "#" + p.toString());
}

function scope() { return state.uf === "BR" ? ALL : ALL.filter((m) => m.uf === state.uf); }

function filtered() {
  const q = norm(state.q);
  const rows = scope().filter((m) => (!q || norm(m.n).includes(q)) && (!state.vf || verdictOf(m) === state.vf));
  const k = state.sort, dir = state.dir;
  return rows.sort((a, b) => {
    const va = keyVal(a, k), vb = keyVal(b, k);
    if (va === null || va === undefined) return 1;
    if (vb === null || vb === undefined) return -1;
    return (typeof va === "string" ? va.localeCompare(vb, "pt-BR") : va - vb) * dir;
  });
}

function renderCards() {
  const s = scope(), c = { apto: 0, nao_apto: 0, critico: 0, sem_dados: 0 };
  s.forEach((m) => c[verdictOf(m)]++);
  const where = state.uf === "BR" ? "Brasil" : UF_NAMES[state.uf];
  $("#cards").innerHTML = `<div class="card"><b>${s.length.toLocaleString("pt-BR")}</b><span>municípios – ${where}</span></div>` +
    Object.keys(c).map((k) => `<div class="card ${k}"><b>${c[k].toLocaleString("pt-BR")}</b><span>${LABEL[k]} (${fmt((100 * c[k]) / s.length)}%)</span></div>`).join("");
}

function renderTable() {
  const rows = filtered();
  const rankOf = new Map(scope().filter((m) => m.idx !== null).sort((a, b) => b.idx - a.idx).map((m, i) => [m.id, i + 1]));
  $("#ttitle").textContent = `Ranking – ${state.uf === "BR" ? "Brasil" : UF_NAMES[state.uf]}`;
  $("#tcount").textContent = `${rows.length.toLocaleString("pt-BR")} municípios`;
  $("#tbl tbody").innerHTML = rows.slice(0, state.limit).map((m) => {
    const v = verdictOf(m), r = m.raw;
    return `<tr data-id="${m.id}" class="${m.id === state.sel ? "sel" : ""}"><td>${rankOf.get(m.id) ?? "–"}</td><td>${m.n}</td><td>${m.uf}</td>
      <td class="num"><b>${fmt(m.idx)}</b></td><td class="num">${fmt(m.puf, 0)}</td><td class="num">${fmt(m.pbr, 0)}</td>
      <td class="num">${fmt(r.ideb_ai)}</td><td class="num">${fmt(r.ideb_af)}</td><td class="num">${fmt(r.agua)}</td><td class="num">${fmt(r.esgoto)}</td>
      <td class="num">${r.capag === null ? "–" : CAPAG_LETTER[r.capag]}</td><td><span class="badge ${v}">${LABEL[v]}</span></td></tr>`;
  }).join("");
  $("#more").style.display = rows.length > state.limit ? "block" : "none";
}

function bar(label, raw, pct, unit) {
  return `<div class="ind"><div class="lab"><span>${label}</span><span>${raw} <small>${unit}</small> · pct. BR ${fmt(pct, 0)}</span></div>
    <div class="bar"><i style="width:${pct ?? 0}%"></i></div></div>`;
}

function renderDetail() {
  const m = BYID.get(state.sel);
  if (!m) return;
  const v = verdictOf(m);
  const specs = META.indicadores;
  const fams = Object.keys(META.familias).map((f) => {
    const inds = specs.filter((s) => s.family === f).map((s) => {
      const raw = s.key === "capag" ? (m.raw.capag === null ? "–" : CAPAG_LETTER[m.raw.capag]) : fmt(m.raw[s.key], s.key.startsWith("ideb") ? 1 : 1);
      return bar(`${s.label} (${s.year})`, raw, m.pct[s.key], s.key === "capag" ? "" : s.unit === "%" ? "%" : "");
    }).join("");
    return `<div class="fam">${META.familias[f]} – nota ${fmt(m.fam[f], 0)} <small>(peso ${META.metodologia.family_weights[f] * 100}%)</small></div>${inds}`;
  }).join("");
  $("#detail").innerHTML = `<h2>${m.n} – ${m.uf}</h2>
    <p class="sub">IBGE ${m.id} · ${m.pop ? m.pop.toLocaleString("pt-BR") + " hab. (est. 2025)" : "população n/d"}</p>
    <div><span class="big">${fmt(m.idx)}</span> <span class="note">Índice LRG (0–100)</span></div>
    <p><span class="badge ${v}">${LABEL[v]}</span> &nbsp;Percentil na UF: <b>${fmt(m.puf, 0)}</b> · no Brasil: <b>${fmt(m.pbr, 0)}</b></p>
    ${fams}
    <p class="note">Barras = percentil nacional de cada indicador (100 = melhor do país). Corte para “apto”: índice ≥ ${state.cut}; “crítico”: índice &lt; ${META.metodologia.critico_cutoff}.</p>`;
}

async function renderMap() {
  if (!map) {
    map = L.map("map", { preferCanvas: true, attributionControl: true, zoomSnap: 0.25 });
    map.attributionControl.addAttribution("Malhas municipais: IBGE");
  }
  if (layer) { map.removeLayer(layer); layer = null; }
  const uf = state.uf, token = ++mapToken;
  $("#mapnote").textContent = uf === "BR" ? "Carregando a malha dos 5.571 municípios…" : "Carregando mapa…";
  if (!GEO.has(uf)) GEO.set(uf, fetch(`geo/${uf}.json`).then((r) => { if (!r.ok) throw new Error(`geo/${uf}.json: HTTP ${r.status}`); return r.json(); }));
  let gj;
  try { gj = await GEO.get(uf); } catch (e) { GEO.delete(uf); $("#mapnote").textContent = "Não foi possível carregar o mapa."; throw e; }
  if (token !== mapToken) return;
  $("#mapnote").textContent = (uf === "BR" ? "Malha municipal IBGE simplificada (Brasil)." : "Malha municipal IBGE (qualidade mínima).") + " Clique em um município.";
  layer = L.geoJSON(gj, {
    style: styleOf,
    onEachFeature: (f, l) => {
      const m = BYID.get(f.properties.id);
      if (!m) return;
      l.bindTooltip(`${m.n}: ${fmt(m.idx)} – ${LABEL[verdictOf(m)]}`);
      l.on("click", () => select(m.id));
    },
  }).addTo(map);
  map.fitBounds(layer.getBounds());
  $("#map").dataset.uf = uf;
  $("#map").dataset.features = gj.features.length;
}

function select(id) { state.sel = id; writeHash(); renderDetail(); renderTable(); if (layer) layer.setStyle(styleOf); }
function rerender({ mapToo = false } = {}) { writeHash(); renderCards(); renderTable(); renderDetail(); if (mapToo) renderMap(); else if (layer) layer.setStyle(styleOf); }

async function init() {
  [ALL, META] = await Promise.all([fetch("data/municipios.json").then((r) => r.json()), fetch("data/meta.json").then((r) => r.json())]);
  ALL.forEach((m) => BYID.set(m.id, m));
  state.cut = META.metodologia.apto_cutoff;
  readHash();
  const ufSel = $("#uf");
  ufSel.innerHTML = `<option value="BR">Brasil – todos os municípios</option>` +
    Object.entries(UF_NAMES).sort((a, b) => a[1].localeCompare(b[1], "pt-BR")).map(([u, n]) => `<option value="${u}">${n}</option>`).join("");
  ufSel.value = state.uf; $("#cut").value = state.cut; $("#cutv").textContent = state.cut;
  ufSel.onchange = () => { state.uf = ufSel.value; state.limit = 100; rerender({ mapToo: true }); };
  $("#q").oninput = (e) => { state.q = e.target.value; renderTable(); };
  $("#vf").onchange = (e) => { state.vf = e.target.value; renderTable(); };
  $("#cut").oninput = (e) => { state.cut = +e.target.value; $("#cutv").textContent = state.cut; rerender(); };
  $("#more").onclick = () => { state.limit += 200; renderTable(); };
  $("#tbl tbody").onclick = (e) => { const tr = e.target.closest("tr"); if (tr) select(tr.dataset.id); };
  document.querySelectorAll("#tbl th").forEach((th) => (th.onclick = () => {
    const k = th.dataset.k === "rank" ? "idx" : th.dataset.k;
    state.dir = state.sort === k ? -state.dir : (k === "n" || k === "uf" ? 1 : -1); state.sort = k; renderTable();
  }));
  rerender({ mapToo: true });
}
init();
