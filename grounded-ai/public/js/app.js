import { groupedBars, ring } from "./charts.js";

const API = "/api";
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const MODES = ["bm25", "semantic", "hybrid"];
const MODE_LABEL = { bm25: "BM25", semantic: "Semantic (LSA)", hybrid: "Hybrid (RRF + MMR)" };
const MODE_COLOR = { bm25: "#fbbf24", semantic: "#38e1ff", hybrid: "#a78bfa" };

const state = { mode: "hybrid", jurisdiction: "US", topK: 5, map: null, galaxy: null, colors: new Map() };

async function api(path, options = {}) {
  const res = await fetch(API + path, options);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(body.detail) ? body.detail.map((d) => d.msg).join("; ") : body.detail;
    throw new Error(detail || `Request failed (${res.status})`);
  }
  return body;
}
const post = (path, data) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });

function toast(text, cls = "") {
  const t = $("toast");
  t.className = `toast on ${cls}`;
  t.textContent = text;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (t.className = "toast"), 3200);
}

// ---------------------------------------------------------------- tabs
const onTab = { lab: initLab, library: loadLibrary, audit: loadAudit };
document.querySelectorAll(".tabs button").forEach((btn) => btn.addEventListener("click", () => {
  document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-selected", String(b === btn)));
  document.querySelectorAll("main > section").forEach((s) => (s.hidden = s.id !== btn.dataset.tab));
  onTab[btn.dataset.tab]?.();
}));

document.addEventListener("click", (e) => {
  const link = e.target.closest("[data-go]");
  if (!link) return;
  e.preventDefault();
  document.querySelector(`.tabs button[data-tab="${link.dataset.go}"]`)?.click();
  window.scrollTo({ top: 0, behavior: "smooth" });
});

function segmented(id, key, after) {
  $(id).addEventListener("click", (e) => {
    const b = e.target.closest("button[data-v]");
    if (!b) return;
    $(id).querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    state[key] = b.dataset.v;
    after?.();
  });
}
segmented("mode-seg", "mode", () => liveSearch(true));
segmented("jur-seg", "jurisdiction", () => liveSearch(true));
$("topk").addEventListener("input", (e) => { state.topK = Number(e.target.value); $("topk-v").textContent = state.topK; liveSearch(true); });

// ---------------------------------------------------------------- stats chips
async function loadStats() {
  try {
    const s = await api("/stats");
    $("chips").innerHTML = `
      <span class="chip live"><b>${s.documents}</b> docs</span>
      <span class="chip"><b>${s.chunks}</b> passages</span>
      <span class="chip"><b>${s.semantic_dims}</b>-d latent</span>
      <span class="chip"><b>${esc(s.generation)}</b></span>
      <span class="chip">${esc(s.database)}</span>`;
    return s;
  } catch {
    $("chips").innerHTML = `<span class="chip bad">API offline</span>`;
  }
}

// ---------------------------------------------------------------- colours + 3-D map
function hslHex(h, s, l) {
  s /= 100; l /= 100;
  const k = (n) => (n + h / 30) % 12;
  const a = s * Math.min(l, 1 - l);
  const f = (n) => Math.round(255 * (l - a * Math.max(-1, Math.min(k(n) - 3, 9 - k(n), 1))));
  return `#${[f(0), f(8), f(4)].map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}
const colorFor = (docId) => state.colors.get(docId) || "#9aa4ff";
const dot = (docId) => `<span class="dot" style="color:${colorFor(docId)}"></span>`;

async function loadMap() {
  try {
    const map = await api("/map");
    state.map = map;
    state.colors = new Map(map.documents.map((d, i) => [d.id, hslHex((i * 137.508 + 190) % 360, 85, 63)]));
    $("legend").innerHTML = map.documents.map((d) => `<span title="${esc(d.title)}">${dot(d.id)}<i>${esc(d.title)}</i></span>`).join("");
    $("map-meta").textContent = `${map.points.length} pts · ${map.dims}-d → 3-d`;
    state.galaxy?.setData(map.points, colorFor);
  } catch (err) {
    $("map-meta").textContent = err.message;
  }
}

async function initGalaxy() {
  const wrap = $("galaxy");
  try {
    const { Galaxy } = await import("./galaxy.js");
    state.galaxy = new Galaxy(wrap, { onHover: showTip });
    if (state.map) state.galaxy.setData(state.map.points, colorFor);
  } catch (err) {
    console.warn("3-D view unavailable:", err);
    wrap.insertAdjacentHTML("beforeend", `<div class="galaxy-fallback">3-D view unavailable in this browser (WebGL or CDN blocked).<br>Everything else works normally.</div>`);
  }
  $("reset-view").addEventListener("click", () => state.galaxy?.resetView());
}

function showTip(point, x, y) {
  const tip = $("galaxy-tip");
  if (!point) { tip.classList.remove("on"); return; }
  tip.innerHTML = `<div class="t">${dot(point.document_id)} ${esc(point.title)}</div>
    <div class="faint mono" style="margin-bottom:4px">passage ${point.position + 1} · ${esc(point.licence)}</div>
    <div class="muted">${esc(point.preview)}…</div>`;
  const wrap = $("galaxy").getBoundingClientRect();
  tip.style.left = `${Math.min(x + 14, wrap.width - 290)}px`;
  tip.style.top = `${Math.min(y + 14, wrap.height - 140)}px`;
  tip.classList.add("on");
}

// ---------------------------------------------------------------- retrieval table + pipeline
function renderRetrieved(results, meta) {
  $("retrieval-meta").textContent = meta || "";
  if (!results.length) {
    $("retrieved").innerHTML = `<tr><td colspan="5" class="faint">No passages matched.</td></tr>`;
    return;
  }
  const top = Math.max(...results.map((r) => r.score)) || 1;
  $("retrieved").innerHTML = results.map((r) => `<tr>
    <td class="num">${r.rank}</td>
    <td>${dot(r.document_id)} <b>${esc(r.title)}</b> <span class="tag">${esc(r.licence)}</span><div class="preview">${esc(r.preview)}</div></td>
    <td class="num">${r.bm25_rank ? `#${r.bm25_rank}<div class="faint">${r.bm25_score}</div>` : `<span class="faint">–</span>`}</td>
    <td class="num">${r.semantic_rank ? `#${r.semantic_rank}<div class="faint">cos ${r.semantic_score}</div>` : `<span class="faint">–</span>`}</td>
    <td class="num" style="min-width:110px"><div class="scorebar"><i style="width:${(100 * r.score) / top}%"></i></div><div class="faint" style="margin-top:4px">${r.score}</div></td>
  </tr>`).join("");
}

const STAGES = ["Retrieve", "Generate", "Verbatim guard", "Cite + audit"];
function renderPipeline(stages, running = false) {
  const max = stages ? Math.max(...stages.map((s) => s.ms), 1) : 1;
  $("pipeline").innerHTML = STAGES.map((name, i) => {
    const s = stages?.[i];
    const cls = s ? "done" : running ? "running" : "";
    return `<div class="stage ${cls}" style="transition-delay:${i * 120}ms">
      <div class="n">STAGE 0${i + 1}${s ? " ✓" : ""}</div>
      <div class="name">${name}</div>
      <div class="ms">${s ? `${s.ms.toFixed(1)} ms` : running ? "…" : "–"}</div>
      <div class="d">${s ? esc(s.detail) : ""}</div>
      <div class="bar" data-w="${s ? Math.max(6, (100 * Math.log1p(s.ms)) / Math.log1p(max)) : 0}"></div>
    </div>`;
  }).join("");
  requestAnimationFrame(() => document.querySelectorAll(".stage .bar").forEach((b, i) => setTimeout(() => (b.style.width = `${b.dataset.w}%`), i * 140)));
}
renderPipeline(null);

// ---------------------------------------------------------------- live search-as-you-type
let liveSeq = 0;
let liveTimer;
function liveSearch(now = false) {
  clearTimeout(liveTimer);
  liveTimer = setTimeout(async () => {
    const q = $("question").value.trim();
    const hint = $("live-hint");
    if (q.length < 3) { hint.className = "live-hint"; hint.textContent = ""; state.galaxy?.clearQuery(); return; }
    const seq = ++liveSeq;
    try {
      const r = await post("/search", { query: q, mode: state.mode, jurisdiction: state.jurisdiction, top_k: state.topK });
      if (seq !== liveSeq) return;
      hint.className = "live-hint on";
      hint.textContent = `● searching as you type: ${r.results.length} matching passages lit up on the map${r.excluded_docs.length ? ` · ${r.excluded_docs.length} documents blocked by ${state.jurisdiction} copyright rules` : ""}. Press Enter for the answer.`;
      renderRetrieved(r.results, `live preview · ${r.ms} ms`);
      state.galaxy?.showQuery(r.query_point, r.results);
    } catch (err) {
      if (seq === liveSeq) { hint.className = "live-hint"; hint.textContent = err.message; }
    }
  }, now ? 0 : 220);
}
$("question").addEventListener("input", () => liveSearch());
$("question").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("ask-form").requestSubmit(); }
});

const EXAMPLES = [
  "What are the four fair use factors?",
  "Can I make a parody of a song and sell it?",
  "Who owns a picture made by AI?",
  "How many days must access be disabled after a complaint in India?",
  "Is storing chunk text in a vector index a copy?",
  "What does CC BY-ND allow?",
];
$("examples").innerHTML = EXAMPLES.map((q) => `<button type="button">${esc(q)}</button>`).join("");
$("examples").addEventListener("click", (e) => {
  if (e.target.tagName !== "BUTTON") return;
  $("question").value = e.target.textContent;
  liveSearch(true);
  $("ask-form").requestSubmit();
});

// ---------------------------------------------------------------- ask
$("ask-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = $("question").value.trim();
  if (!question) return;
  const btn = $("ask-btn");
  btn.disabled = true;
  btn.textContent = "Thinking…";
  renderPipeline(null, true);
  $("answer").innerHTML = `<div class="answer"><span class="caret"></span></div>`;
  try {
    const data = await post("/ask", { question, jurisdiction: state.jurisdiction, top_k: state.topK, mode: state.mode });
    const t = data.trace;
    renderPipeline(t.stages);
    $("trace-total").textContent = `${t.total_ms.toFixed(1)} ms total`;
    renderRetrieved(t.retrieved, `${MODE_LABEL[t.retrieval_mode]} · answer context`);
    state.galaxy?.showQuery(t.query_point, t.retrieved);
    $("answer-panel").scrollIntoView({ behavior: "smooth", block: "nearest" });
    await typeAnswer(data);
    renderCompliance(data.compliance);
    loadStats();
  } catch (err) {
    $("answer").innerHTML = `<div class="bad">${esc(err.message)}</div>`;
    renderPipeline(null);
  } finally {
    btn.disabled = false;
    btn.textContent = "Get answer →";
  }
});

function linkCitations(text, citations) {
  const known = new Set(citations.map((c) => c.index));
  return esc(text).replace(/\[(\d+)\]/g, (m, n) => (known.has(Number(n)) ? `<sup><a href="#cite-${n}">${n}</a></sup>` : m));
}

async function typeAnswer({ answer, citations, compliance: c }) {
  const box = $("answer");
  const words = answer.split(/(\s+)/);
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduce) {
    box.innerHTML = `<div class="answer"><span id="typed"></span><span class="caret"></span></div>`;
    const typed = $("typed");
    const step = Math.max(1, Math.round(words.length / 90));
    for (let i = 0; i < words.length; i += step) {
      typed.textContent = words.slice(0, i + step).join("");
      await new Promise((r) => setTimeout(r, 14));
    }
  }
  const cites = citations.map((x) => `<div class="cite" id="cite-${x.index}">
      <span class="n">${x.index}</span>
      <div style="min-width:0"><div class="t">${dot(x.document_id)} ${esc(x.title)}${x.page ? `, p. ${x.page}` : ""}</div>
      <div class="muted" style="font-size:12.5px">${esc(x.owner || "Unknown owner")} · <span class="tag">${esc(x.licence)}</span>
      ${x.source_url ? `<a href="${esc(x.source_url)}" target="_blank" rel="noopener">source ↗</a>` : ""}</div></div></div>`).join("");
  const note = c.generation_mode === "extractive"
    ? `<div class="notice">Extractive mode: no LLM key is set, so the answer is made of short attributed quotations (≤ ${c.quote_limit} words each). Set <span class="mono">LLM_API_KEY</span> for written answers.</div>` : "";
  box.innerHTML = `<div class="answer">${linkCitations(answer, citations)}</div>${cites ? `<div class="cites">${cites}</div>` : ""}${note}`;
  $("answer-tags").innerHTML = `<span class="tag">${esc(c.generation_mode)}</span><span class="tag">${esc(c.jurisdiction)}</span>`;
}

function renderCompliance(c) {
  const overlap = c.overlap_pct / 100;
  const usedLimit = c.overlap_limit ? c.overlap_pct / c.overlap_limit : 0;
  const color = c.within_overlap_limit || c.generation_mode === "extractive" ? "#34d399" : "#fbbf24";
  $("compliance").innerHTML = `
    <div class="gauges">
      <div class="gauge">${ring(overlap, { color, label: `${Math.round(c.overlap_pct)}%` })}<div class="l">verbatim overlap</div></div>
      <div class="gauge">${ring(Math.min(1, usedLimit), { label: `${Math.round(100 * Math.min(1, usedLimit))}%` })}<div class="l">of ${c.overlap_limit}% limit used</div></div>
      <div class="gauge">${ring(c.trimmed_quotes.length ? 1 : 0, { color: c.trimmed_quotes.length ? "#fbbf24" : "#34d399", label: String(c.trimmed_quotes.length) })}<div class="l">quotes trimmed</div></div>
    </div>
    <dl class="kv">
      <dt>Rule</dt><dd>${c.jurisdiction === "IN" ? "Fair dealing (Copyright Act 1957 s.52)" : "Fair use (17 U.S.C. § 107)"} · quote limit ${c.quote_limit} words</dd>
      <dt>Status</dt><dd>${c.generation_mode === "extractive"
        ? `<span class="tag ok">quoted excerpts</span> <span class="muted">each ≤ ${c.quote_limit} words and attributed; the overlap limit applies to generated prose</span>`
        : c.within_overlap_limit ? `<span class="tag ok">within limit</span>` : `<span class="tag warn">over limit</span>`}</dd>
      <dt>Licences</dt><dd>${c.licences.map((l) => `<span class="tag">${esc(l)}</span>`).join("") || "none"}</dd>
      <dt>Excluded</dt><dd>${c.excluded_docs.length ? c.excluded_docs.map((d) => `<span class="tag bad">${esc(d)}</span>`).join(" ") : "none"}</dd>
      ${c.trimmed_quotes.length ? `<dt>Trimmed</dt><dd>${c.trimmed_quotes.map((q) => `<div class="mono muted">“${esc(q)}”</div>`).join("")}</dd>` : ""}
    </dl>`;
}

// ---------------------------------------------------------------- model lab
let cases = null;
const results = { bm25: [], semantic: [], hybrid: [] };

async function initLab() {
  if (cases) return;
  try {
    cases = (await api("/eval/cases")).cases;
    $("case-count").textContent = `${cases.length} labelled questions × ${MODES.length} retrievers.`;
    $("eval-rows").innerHTML = cases.map((c, i) => `<tr>
      <td><div>${esc(c.question)}</div><span class="kind">${esc(c.kind)} · ${esc(c.jurisdiction)}</span></td>
      <td class="muted" style="font-size:12.5px">${c.expected.map(esc).join("<br>")}</td>
      ${MODES.map((m) => `<td><span class="cell" id="cell-${m}-${i}">·</span></td>`).join("")}</tr>`).join("");
    renderLabCharts();
  } catch (err) {
    $("eval-status").textContent = err.message;
  }
}

function summary(list) {
  const n = list.length || 0;
  if (!n) return null;
  const avg = (f) => list.reduce((a, r) => a + f(r), 0) / n;
  return { n, hit: avg((r) => +r.hit), hit1: avg((r) => +(r.rank === 1)), mrr: avg((r) => r.reciprocal_rank), ndcg: avg((r) => r.ndcg), ms: avg((r) => r.ms) };
}

function renderLabCharts() {
  const s = Object.fromEntries(MODES.map((m) => [m, summary(results[m])]));
  $("metric-cards").innerHTML = MODES.map((m) => {
    const v = s[m];
    const row = (label, val) => `<div class="row"><span>${label}</span><div class="scorebar"><i style="width:${(val ?? 0) * 100}%;background:${MODE_COLOR[m]}"></i></div><b>${val == null ? "–" : val.toFixed(3)}</b></div>`;
    return `<div class="metric">
      <div class="mode"><span class="dot" style="color:${MODE_COLOR[m]}"></span>${MODE_LABEL[m]}</div>
      <div class="big">${v ? v.mrr.toFixed(3) : "–"}</div><div class="sub">MRR · ${v ? `${v.n}/${cases?.length ?? "?"} questions · ${v.ms.toFixed(1)} ms avg` : "not run yet"}</div>
      <div class="rows">${row("Hit@k", v?.hit)}${row("Hit@1", v?.hit1)}${row("nDCG@k", v?.ndcg)}</div></div>`;
  }).join("");
  $("chart-overall").innerHTML = groupedBars({
    groups: ["Hit@k", "Hit@1", "MRR", "nDCG@k"],
    series: MODES.map((m) => ({ name: MODE_LABEL[m], color: MODE_COLOR[m], values: s[m] ? [s[m].hit, s[m].hit1, s[m].mrr, s[m].ndcg] : [] })),
  });
  const kindMrr = (m, kind) => summary(results[m].filter((r) => r.kind === kind))?.mrr;
  $("chart-kind").innerHTML = groupedBars({
    groups: ["keyword", "paraphrase"],
    series: MODES.map((m) => ({ name: MODE_LABEL[m], color: MODE_COLOR[m], values: [kindMrr(m, "keyword"), kindMrr(m, "paraphrase")] })),
  });
}

$("run-eval").addEventListener("click", async () => {
  await initLab();
  if (!cases) return;
  const btn = $("run-eval");
  btn.disabled = true;
  const k = Number($("eval-k").value);
  MODES.forEach((m) => { results[m] = []; cases.forEach((_, i) => { const c = $(`cell-${m}-${i}`); c.className = "cell"; c.textContent = "·"; }); });
  renderLabCharts();
  const jobs = MODES.flatMap((m) => cases.map((_, i) => ({ m, i })));
  let done = 0;
  const started = performance.now();
  const worker = async () => {
    while (jobs.length) {
      const { m, i } = jobs.shift();
      const cell = $(`cell-${m}-${i}`);
      cell.className = "cell run";
      cell.textContent = "…";
      try {
        const r = await post("/eval/case", { index: i, mode: m, k });
        results[m].push(r);
        cell.className = `cell ${r.rank === 1 ? "r1" : r.rank ? "rk" : "miss"}`;
        cell.textContent = r.rank ? `#${r.rank}` : "miss";
        cell.title = `${r.ranking.join(" → ")} (${r.ms} ms)`;
      } catch {
        cell.className = "cell miss";
        cell.textContent = "err";
      }
      done += 1;
      $("eval-progress").style.width = `${(100 * done) / (MODES.length * cases.length)}%`;
      $("eval-status").textContent = `Running… ${done}/${MODES.length * cases.length} evaluations · ${((performance.now() - started) / 1000).toFixed(1)} s`;
      renderLabCharts();
    }
  };
  await Promise.all([worker(), worker(), worker(), worker()]);
  const best = MODES.map((m) => [m, summary(results[m])?.mrr ?? 0]).sort((a, b) => b[1] - a[1])[0];
  $("eval-status").textContent = `Done: ${done} evaluations in ${((performance.now() - started) / 1000).toFixed(1)} s · best MRR: ${MODE_LABEL[best[0]]} (${best[1].toFixed(3)})`;
  btn.disabled = false;
  toast("Benchmark complete", "ok");
});

$("compare-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const q = $("compare-q").value.trim();
  if (!q) return;
  $("compare").innerHTML = MODES.map((m) => `<div class="col"><div class="mode"><span class="dot" style="color:${MODE_COLOR[m]}"></span> <b>${MODE_LABEL[m]}</b></div><div class="faint mono">searching…</div></div>`).join("");
  const all = await Promise.all(MODES.map((m) => post("/search", { query: q, mode: m, top_k: 5 }).catch((err) => ({ error: err.message }))));
  $("compare").innerHTML = all.map((r, i) => {
    const m = MODES[i];
    const body = r.error ? `<div class="bad">${esc(r.error)}</div>`
      : r.results.length ? `<ol>${r.results.map((x) => `<li>${dot(x.document_id)} ${esc(x.title)} <span class="faint mono">${x.score}</span></li>`).join("")}</ol>`
      : `<div class="faint">no matches</div>`;
    return `<div class="col"><div><span class="dot" style="color:${MODE_COLOR[m]}"></span> <b>${MODE_LABEL[m]}</b> <span class="faint mono">${r.ms ?? ""} ms</span></div>${body}</div>`;
  }).join("");
});

// ---------------------------------------------------------------- library
const drop = $("drop");
["dragenter", "dragover"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave", "drop"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", (e) => {
  if (e.dataTransfer.files.length) { $("file").files = e.dataTransfer.files; showFile(); }
});
$("file").addEventListener("change", showFile);
function showFile() {
  const f = $("file").files[0];
  $("file-name").textContent = f ? `${f.name} · ${(f.size / 1024).toFixed(1)} KB` : "";
  if (f && !$("title").value) $("title").placeholder = f.name.replace(/\.[^.]+$/, "");
}

async function loadLibrary() {
  try {
    const [docs, s] = await Promise.all([api("/documents"), api("/stats")]);
    $("index-stats").innerHTML = [
      [s.documents, "documents"], [s.chunks, "passages"], [s.semantic_dims, "latent dimensions"], [s.vocabulary, "vocabulary terms"],
    ].map(([v, l]) => `<div class="stat"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
    $("docs").innerHTML = docs.map((d) => `<tr>
      <td>${dot(d.id)}</td>
      <td>${d.source_url ? `<a href="${esc(d.source_url)}" target="_blank" rel="noopener">${esc(d.title)}</a>` : esc(d.title)}<div class="faint mono">${esc(d.filename)}</div></td>
      <td>${esc(d.owner)}</td><td><span class="tag">${esc(d.licence)}</span><span class="tag">${esc(d.jurisdiction)}</span></td>
      <td class="num">${d.chunk_count}</td>
      <td><button class="btn danger" data-id="${d.id}" data-title="${esc(d.title)}">Take down</button></td></tr>`).join("")
      || `<tr><td colspan="6" class="faint">No documents yet.</td></tr>`;
  } catch (err) {
    $("docs").innerHTML = `<tr><td colspan="6" class="bad">${esc(err.message)}</td></tr>`;
  }
}

$("docs").addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-id]");
  if (!btn) return;
  const reason = prompt(`Take down "${btn.dataset.title}"?\nThis deletes the document, its passages and its index entries.\n\nReason (recorded in the audit log):`);
  if (reason === null) return;
  try {
    await api(`/documents/${btn.dataset.id}?reason=${encodeURIComponent(reason)}`, { method: "DELETE" });
    toast(`Taken down: ${btn.dataset.title}`);
    await Promise.all([loadLibrary(), loadMap(), loadStats()]);
  } catch (err) { toast(err.message, "bad"); }
});

$("upload-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const file = $("file").files[0];
  if (!file) { $("upload-msg").innerHTML = `<span class="bad">Choose a file first.</span>`; return; }
  const form = new FormData();
  form.append("file", file);
  form.append("title", $("title").value);
  form.append("owner", $("owner").value);
  form.append("licence", $("licence").value);
  form.append("jurisdiction", $("doc-jurisdiction").value);
  form.append("source_url", $("source").value);
  const btn = $("upload-btn");
  btn.disabled = true;
  btn.textContent = "Indexing…";
  try {
    const doc = await api("/documents", { method: "POST", body: form });
    $("upload-msg").innerHTML = `<span class="ok">Added “${esc(doc.title)}”: ${doc.chunk_count} passages indexed. It now has its own cluster in the semantic map.</span>`;
    e.target.reset();
    $("licence").value = "CC-BY-4.0";
    $("file-name").textContent = "";
    await Promise.all([loadLibrary(), loadMap(), loadStats()]);
  } catch (err) {
    $("upload-msg").innerHTML = `<span class="bad">${esc(err.message)}</span>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "Upload & index";
  }
});

// ---------------------------------------------------------------- audit
async function loadAudit() {
  try {
    const [report, events] = await Promise.all([api("/audit/report"), api("/audit?limit=150")]);
    const cites = report.documents.reduce((a, d) => a + d.times_cited, 0);
    $("audit-stats").innerHTML = [
      [report.documents.length, "documents in library"], [report.total_queries, "questions answered"], [cites, "citations issued"], [report.takedowns.length, "takedowns"],
    ].map(([v, l]) => `<div class="stat panel"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
    const maxCite = Math.max(1, ...report.documents.map((d) => d.times_cited));
    $("report").innerHTML = report.documents.map((d) => `<tr>
      <td>${dot(d.document_id)} ${esc(d.title)}<div class="faint" style="font-size:12px">${esc(d.owner)}</div></td>
      <td><span class="tag">${esc(d.licence)}</span></td>
      <td class="num" style="min-width:120px"><div class="scorebar"><i style="width:${(100 * d.times_cited) / maxCite}%"></i></div><div class="faint" style="margin-top:4px">${d.times_cited}</div></td></tr>`).join("");
    const mix = Object.entries(report.licence_breakdown);
    $("licence-mix").innerHTML = `<div class="chart">${groupedBars({
      groups: mix.map(([l]) => l), series: [{ name: "documents", color: "#a78bfa", values: mix.map(([, n]) => n) }],
      max: Math.max(1, ...mix.map(([, n]) => n)), format: (v) => String(Math.round(v)),
    })}</div>`;
    $("events").innerHTML = events.map((ev) => `<tr><td class="num">${esc(ev.timestamp.replace("T", " ").slice(0, 19))}</td>
      <td><span class="tag ${ev.action === "takedown" ? "bad" : ev.action === "cite" ? "ok" : ""}">${esc(ev.action)}</span></td>
      <td class="num">${ev.document_id ?? ""}</td><td class="mono muted" style="overflow-wrap:anywhere">${esc(ev.details)}</td></tr>`).join("");
  } catch (err) {
    $("audit-stats").innerHTML = `<div class="bad">${esc(err.message)}</div>`;
  }
}
$("refresh-audit").addEventListener("click", loadAudit);

// ---------------------------------------------------------------- boot
// Deep links for demos: #lab / #library / #audit open a tab, ?q=... asks a question,
// ?mode=semantic and ?j=IN preselect the retriever and jurisdiction, ?run=1 starts the benchmark.
function pick(segId, key, value) {
  const b = $(segId).querySelector(`button[data-v="${CSS.escape(value)}"]`);
  if (b) { $(segId).querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b))); state[key] = value; }
}

async function boot() {
  loadStats();
  await Promise.all([initGalaxy(), loadMap()]);
  const params = new URLSearchParams(location.search);
  if (params.get("mode")) pick("mode-seg", "mode", params.get("mode"));
  if (params.get("j")) pick("jur-seg", "jurisdiction", params.get("j").toUpperCase());
  const tab = location.hash.slice(1);
  if (tab) document.querySelector(`.tabs button[data-tab="${CSS.escape(tab)}"]`)?.click();
  if (params.get("q")) {
    $("question").value = params.get("q");
    liveSearch(true);
    $("ask-form").requestSubmit();
  }
  if (tab === "lab" && params.get("run")) $("run-eval").click();
}
boot();
