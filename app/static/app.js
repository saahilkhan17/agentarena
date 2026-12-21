"use strict";
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let state = { providers: [], tasks: [], dashboard: null, currentExec: null, poll: null };

async function api(path, opts) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts });
  if (!res.ok) { const body = await res.json().catch(() => ({})); throw new Error(body.detail || `Request failed (${res.status})`); }
  return res.json();
}
function toast(msg) {
  const t = $("#toast"); t.textContent = msg; t.hidden = false;
  clearTimeout(t._h); t._h = setTimeout(() => (t.hidden = true), 3200);
}

/* ---------- view routing ---------- */
const TITLES = {
  overview: ["Overview", "Every number below traces back to a stored test result."],
  agents: ["Agents", "Configure providers. Secrets are referenced by env-var name only — never stored, never shown."],
  benchmarks: ["Benchmark library", "10 reproducible tasks. Same starter, same tests, same timeout for every agent."],
  run: ["Run & import", "Each agent works in its own isolated copy. Manual results are evaluated identically."],
  compare: ["Compare", "Measured results side by side — no invented rankings."],
  history: ["History", "Every execution is kept: patches, tests, findings and scores."],
};
function showView(name) {
  $$(".nav button").forEach(b => b.classList.toggle("active", b.dataset.view === name));
  $$(".view").forEach(v => (v.hidden = v.id !== `view-${name}`));
  $("#viewTitle").textContent = TITLES[name][0];
  $("#viewSub").textContent = TITLES[name][1];
  $("#sidebar").classList.remove("open");
  if (name === "overview") loadOverview();
  if (name === "agents") loadProviders();
  if (name === "benchmarks") renderTasks();
  if (name === "run") { loadProviders(true); loadLive(); }
  if (name === "compare") loadCompare();
  if (name === "history") loadHistory();
}
$$(".nav button").forEach(b => b.addEventListener("click", () => showView(b.dataset.view)));
$("#menuBtn").addEventListener("click", () => {
  const sb = $("#sidebar"); sb.classList.toggle("open");
  $("#menuBtn").setAttribute("aria-expanded", sb.classList.contains("open"));
});

/* ---------- badges & scores ---------- */
function statusBadge(status, flagged) {
  if (flagged) return `<span class="badge red">⚑ security flagged</span>`;
  const map = { completed: ["green", "completed"], imported: ["green", "imported"], queued: ["gray", "queued"],
    running: ["amber", "running"], failed: ["red", "failed"], timeout: ["rust", "timed out"] };
  const [cls, label] = map[status] || ["gray", esc(status)];
  return `<span class="badge ${cls}">${label}</span>`;
}
function scoreCell(ex) {
  if (ex.score === null || ex.score === undefined) return `<span class="muted">no score</span>`;
  const cls = ex.score >= 85 ? "var(--green)" : ex.score >= 60 ? "var(--ink)" : ex.score >= 40 ? "var(--amber)" : "var(--red)";
  return `<span class="score mono" style="color:${cls}">${Number(ex.score).toFixed(1)}</span>`;
}
function execRow(ex) {
  return `<div class="row clickable" data-exec="${ex.id}" tabindex="0" role="button" aria-label="Open execution ${ex.id}">
    <div class="grow"><div class="title">${esc(ex.provider || "—")}</div>
    <div class="sub">${esc(ex.task_name || ex.task_slug || "")} · #${ex.id} · ${ex.tests_passed}/${ex.tests_total} tests · ${ex.duration_seconds}s</div></div>
    ${statusBadge(ex.status, ex.security_flagged)} ${scoreCell(ex)}</div>`;
}
function bindExecRows(root) {
  $$("[data-exec]", root).forEach(el => {
    el.addEventListener("click", () => openExecution(+el.dataset.exec));
    el.addEventListener("keydown", e => { if (e.key === "Enter") openExecution(+el.dataset.exec); });
  });
}

/* ---------- overview ---------- */
async function loadOverview() {
  try {
    const d = await api("/api/dashboard"); state.dashboard = d;
    const success = d.success_rate === null ? "—" : `${d.success_rate}%`;
    const avg = d.average_score === null ? "—" : d.average_score;
    $("#stats").innerHTML = [
      [d.total_evaluations, "evaluations scored"], [d.available_agents, "agents available"],
      [d.tasks, "benchmark tasks"], [d.completed_runs, "completed runs"], [avg, "average score / 100"],
    ].map(([v, k]) => `<div class="stat"><div class="v">${v}</div><div class="k">${k}</div></div>`).join("")
      + `<div class="stat"><div class="v">${success}</div><div class="k">success rate (score ≥ 60)</div></div>`;
    $("#recentList").innerHTML = d.recent.length ? d.recent.map(execRow).join("") : `<p class="muted">No evaluations yet — open “Run & import” and start one.</p>`;
    $("#failureList").innerHTML = d.recent_failures.length ? d.recent_failures.map(execRow).join("") : `<p class="muted">No failed executions recorded.</p>`;
    bindExecRows($("#view-overview"));
  } catch (e) { toast(e.message); }
}

/* ---------- providers ---------- */
async function loadProviders(preserveChecks) {
  try {
    const providers = await api("/api/providers"); state.providers = providers;
    $("#providerList").innerHTML = providers.map(p => `
      <div class="row">
        <div class="grow"><div class="title">${esc(p.name)} <span class="badge ${p.kind === "reference" ? "amber" : p.kind === "manual" ? "gray" : "green"}">${esc(p.kind)}</span></div>
        <div class="sub">${p.available ? `available${p.version ? " · " + esc(p.version) : ""}` : "not available"} · ${esc(p.detail || "")}
        ${p.auth_env_var ? `· auth env <span class="mono">${esc(p.auth_env_var)}</span>: ${p.auth_env_present ? "set" : "not set"}` : ""} · ${p.executions} executions</div></div>
        ${p.enabled ? "" : '<span class="badge gray">disabled</span>'}
        <button class="btn small" data-test="${p.id}">Test availability</button>
        <button class="btn small" data-toggle="${p.id}">${p.enabled ? "Disable" : "Enable"}</button>
      </div>`).join("");
    $$("#providerList [data-test]").forEach(b => b.addEventListener("click", async () => {
      const r = await api(`/api/providers/${b.dataset.test}/test`, { method: "POST" });
      toast(r.available ? `${r.detail}` : `Unavailable: ${r.detail}`); loadProviders();
    }));
    $$("#providerList [data-toggle]").forEach(b => b.addEventListener("click", async () => {
      const p = providers.find(x => x.id === +b.dataset.toggle);
      await api(`/api/providers/${p.id}`, { method: "PATCH", body: JSON.stringify({ enabled: !p.enabled }) });
      loadProviders();
    }));
    renderRunProviders(preserveChecks);
  } catch (e) { toast(e.message); }
}
$("#providerForm").addEventListener("submit", async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api("/api/providers", { method: "POST", body: JSON.stringify({
      name: fd.get("name"), binary: fd.get("binary"), command_template: fd.get("command_template"),
      auth_env_var: fd.get("auth_env_var"), kind: "cli", enabled: true }) });
    $("#providerMsg").textContent = "Provider added."; e.target.reset(); loadProviders();
  } catch (err) { $("#providerMsg").textContent = err.message; }
});

/* ---------- tasks ---------- */
const DIFF_BADGE = { easy: "green", medium: "amber", hard: "red" };
function renderTasks() {
  const q = $("#taskSearch").value.toLowerCase(), cat = $("#taskCategory").value;
  const list = state.tasks.filter(t => (!cat || t.category === cat) &&
    (`${t.name} ${t.description} ${t.category}`.toLowerCase().includes(q)));
  $("#taskList").innerHTML = list.length ? list.map(t => `
    <article class="task">
      <div class="meta"><span class="badge gray">${esc(t.category)}</span><span class="badge ${DIFF_BADGE[t.difficulty] || "gray"}">${esc(t.difficulty)}</span></div>
      <h3>${esc(t.name)}</h3><p>${esc(t.description)}</p>
      <ul>${(t.acceptance_criteria || []).map(a => `<li>${esc(a)}</li>`).join("")}</ul>
      <div class="foot"><span class="muted mono">${esc(t.slug)} · ≤${t.max_execution_seconds}s</span>
      <button class="btn small primary" data-run-task="${esc(t.slug)}">Run this task</button></div>
    </article>`).join("") : `<p class="muted">No tasks match.</p>`;
  $$("#taskList [data-run-task]").forEach(b => b.addEventListener("click", () => {
    showView("run"); $("#runTask").value = b.dataset.runTask; $("#importTask").value = b.dataset.runTask;
  }));
}
$("#taskSearch").addEventListener("input", renderTasks);
$("#taskCategory").addEventListener("change", renderTasks);

function fillTaskSelects() {
  const opts = state.tasks.map(t => `<option value="${esc(t.slug)}">${esc(t.name)}</option>`).join("");
  $("#runTask").innerHTML = opts; $("#importTask").innerHTML = opts; $("#compareTask").innerHTML = opts;
  const cats = [...new Set(state.tasks.map(t => t.category))];
  $("#taskCategory").innerHTML = `<option value="">All categories</option>` + cats.map(c => `<option>${esc(c)}</option>`).join("");
}

/* ---------- run / import ---------- */
function renderRunProviders(preserveChecks) {
  const checked = preserveChecks ? new Set($$("#runProviders input:checked").map(i => i.value)) : new Set();
  $("#runProviders").innerHTML = state.providers.map(p => `
    <label><input type="checkbox" value="${p.id}" ${p.enabled ? "" : "disabled"} ${checked.has(String(p.id)) || (!preserveChecks && p.kind === "reference") ? "checked" : ""}>
    ${esc(p.name)} <span class="muted">(${p.available ? "available" : "unavailable"}${p.kind === "reference" ? ", synthetic" : ""})</span></label>`).join("");
}
$("#runForm").addEventListener("submit", async e => {
  e.preventDefault();
  const ids = $$("#runProviders input:checked").map(i => +i.value);
  if (!ids.length) { $("#runMsg").textContent = "Select at least one agent."; return; }
  try {
    const r = await api("/api/runs", { method: "POST", body: JSON.stringify({ task_slug: $("#runTask").value, provider_ids: ids }) });
    $("#runMsg").textContent = `Run #${r.run_id} started (${ids.length} execution(s)).`; loadLive(); startPolling();
  } catch (err) { $("#runMsg").textContent = err.message; }
});
$("#importForm").addEventListener("submit", async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = { task_slug: $("#importTask").value, provider_name: fd.get("provider_name"),
                 patch_text: fd.get("patch_text") || null, logs: "" };
  if (fd.get("file_content")?.trim()) body.files = { "app.py": fd.get("file_content") };
  if (!body.patch_text && !body.files) { $("#importMsg").textContent = "Paste a patch or a full app.py."; return; }
  try {
    const r = await api("/api/import", { method: "POST", body: JSON.stringify(body) });
    $("#importMsg").textContent = `Imported as execution #${r.execution_id}; evaluating now.`; loadLive(); startPolling();
  } catch (err) { $("#importMsg").textContent = err.message; }
});

async function fetchExecutions() {
  const runs = await api("/api/runs?limit=20").catch(() => []);
  return runs.flatMap(r => r.executions || []);
}
async function loadLive() {
  const execs = (await fetchExecutions()).slice(0, 10);
  $("#liveList").innerHTML = execs.length ? execs.map(execRow).join("") : `<p class="muted">No executions yet. Start a run above.</p>`;
  bindExecRows($("#liveList"));
  const anyRunning = execs.some(e => e.status === "queued" || e.status === "running");
  $("#liveDot").hidden = !anyRunning;
  if (!anyRunning && state.poll) { clearInterval(state.poll); state.poll = null; }
}
function startPolling() {
  if (state.poll) return;
  state.poll = setInterval(() => { loadLive(); }, 2500);
}

/* ---------- compare ---------- */
async function loadCompare() {
  const slug = $("#compareTask").value || state.tasks[0]?.slug;
  if (!slug) return;
  $("#compareTask").value = slug;
  const data = await api(`/api/compare?task_slug=${encodeURIComponent(slug)}`);
  const rows = data.rows;
  if (!rows.length) { $("#compareBody").innerHTML = `<div class="card"><p class="muted">No scored executions for this task yet. Run it from “Run & import”, then come back.</p></div>`; return; }
  const best = rows[0];
  const colors = { functional: "var(--green)", compliance: "var(--ink)", quality: "var(--amber)", security: "var(--rust)", regression: "#8a877f" };
  const maxWeights = { functional: 40, compliance: 20, quality: 15, security: 15, regression: 10 };
  $("#compareBody").innerHTML = `
    <div class="card">
      <h2>${esc(data.task_name)} — ${rows.length} scored execution(s)</h2>
      <div class="legend">${Object.keys(colors).map(k => `<span><i style="background:${colors[k]}"></i>${k}</span>`).join("")}</div>
      <div style="overflow-x:auto"><table>
        <thead><tr><th>Agent</th><th>Score</th><th style="min-width:220px">Breakdown</th><th>Tests</th><th>Findings</th><th>Time</th><th>Usage</th><th></th></tr></thead>
        <tbody>${rows.map(r => `<tr>
          <td><b>${esc(r.provider)}</b>${r.kind === "reference" ? ' <span class="badge amber">synthetic</span>' : ""}<br><span class="muted">#${r.execution_id} · ${esc(r.verdict)}</span></td>
          <td class="score mono">${Number(r.score).toFixed(1)}</td>
          <td><div class="stack">${Object.entries(r.breakdown).map(([k, v]) =>
            `<div style="width:${(v / 100) * 100}%;background:${colors[k]}" title="${k}: ${v}/${maxWeights[k]}"></div>`).join("")}</div></td>
          <td class="mono">${r.tests_passed}/${r.tests_total}</td>
          <td>${r.findings ? `<span class="dot bad"></span>${r.findings}` : "0"}</td>
          <td class="mono">${r.duration_seconds}s</td>
          <td class="muted">${r.usage?.tokens ? r.usage.tokens + " tok" : "unavailable"}</td>
          <td><button class="btn small" data-exec="${r.execution_id}">Inspect</button></td></tr>`).join("")}
        </tbody></table></div>
      <p class="muted">Stacked segments are earned points out of 100 (functional 40 · compliance 20 · quality 15 · security 15 · regression 10).${rows.some(r => r.flagged) ? " ⚑ = mandatory security failure flagged." : ""}</p>
    </div>`;
  bindExecRows($("#compareBody"));
  $("#exportBest").onclick = () => window.open(`/api/executions/${best.execution_id}/report`, "_blank");
}
$("#compareTask").addEventListener("change", loadCompare);

/* ---------- history ---------- */
async function loadHistory() {
  const runs = await api("/api/runs");
  $("#historyList").innerHTML = runs.length ? runs.map(r => `
    <div class="card" style="margin-bottom:10px">
      <div class="row" style="border:0"><div class="grow"><div class="title">Run #${r.id} — ${esc(r.task_name)}</div>
      <div class="sub">${esc(r.status)} · ${new Date(r.created_at).toLocaleString()}</div></div>
      <button class="btn small" data-rerun="${r.id}">Re-run agents</button></div>
      ${r.executions.map(execRow).join("")}
    </div>`).join("") : `<p class="muted">No runs yet.</p>`;
  bindExecRows($("#historyList"));
  $$("#historyList [data-rerun]").forEach(b => b.addEventListener("click", async () => {
    const r = await api(`/api/runs/${b.dataset.rerun}/rerun`, { method: "POST" });
    toast(r.execution_ids.length ? `Re-run #${r.run_id} started.` : "Nothing re-runnable (manual imports need their artifact).");
    loadHistory();
  }));
}
$("#refreshHistory").addEventListener("click", loadHistory);

/* ---------- execution detail drawer ---------- */
function diffHtml(diff) {
  if (!diff) return `<p class="muted">No diff recorded.</p>`;
  return `<pre>${esc(diff).split("\n").map(l => {
    const cls = l.startsWith("+") && !l.startsWith("+++") ? "diff-add" : l.startsWith("-") && !l.startsWith("---") ? "diff-del" : l.startsWith("@@") ? "diff-hunk" : "";
    return cls ? `<span class="${cls}">${l}</span>` : l;
  }).join("\n")}</pre>`;
}
async function openExecution(id) {
  try {
    const ex = await api(`/api/executions/${id}`); state.currentExec = ex;
    $("#drawerTitle").textContent = `${ex.provider} — execution #${ex.id}`;
    const ev = ex.evaluation;
    const bar = (label, v, max) => {
      const pct = max ? Math.round((v / max) * 100) : 0;
      const cls = pct >= 80 ? "good" : pct >= 45 ? "mid" : "bad";
      return `<div class="bar-row"><span>${label}</span><div class="bar-track"><div class="bar-fill ${cls}" style="width:${pct}%"></div></div><span class="mono">${Number(v).toFixed(1)}/${max}</span></div>`;
    };
    $("#drawerBody").innerHTML = `
      <p>${statusBadge(ex.status, ex.security_flagged)} <span class="muted">${esc(ex.task_name || "")}</span></p>
      ${ev ? `<h3>Score ${Number(ev.total).toFixed(1)} / 100 — ${esc(ev.verdict)}</h3>
        <div class="bars">${bar("Functional", ev.functional, 40)}${bar("Compliance", ev.compliance, 20)}${bar("Quality", ev.quality, 15)}${bar("Security", ev.security, 15)}${bar("Regression", ev.regression, 10)}</div>`
        : `<p class="muted">Not evaluated yet (status: ${esc(ex.status)}).</p>`}
      <dl class="kv">
        <dt>Duration</dt><dd class="mono">${ex.duration_seconds}s</dd>
        <dt>Changed files</dt><dd class="mono">${esc((ex.changed_files || []).join(", ") || "—")}</dd>
        <dt>Token usage</dt><dd>${ex.usage?.tokens ? esc(ex.usage.tokens) : "unavailable"}</dd>
        <dt>Est. cost</dt><dd>${ex.usage?.cost_usd !== null && ex.usage?.cost_usd !== undefined ? "$" + esc(ex.usage.cost_usd) : "unavailable"}</dd>
        ${ex.error ? `<dt>Error</dt><dd>${esc(ex.error)}</dd>` : ""}
      </dl>
      <h3>Security findings (${ex.findings.length})</h3>
      ${ex.findings.length ? `<table><thead><tr><th>Severity</th><th>Rule</th><th>Location</th><th>Detail</th></tr></thead><tbody>
        ${ex.findings.map(f => `<tr><td><span class="dot ${f.severity === "high" ? "bad" : f.severity === "medium" ? "warn" : "ok"}"></span>${esc(f.severity)}</td><td class="mono">${esc(f.rule)}</td><td class="mono">${esc(f.file)}:${f.line}</td><td>${esc(f.message)}</td></tr>`).join("")}</tbody></table>`
        : `<p class="muted">No security findings.</p>`}
      <h3>Tests (${ex.tests.filter(t => t.status === "passed").length}/${ex.tests.length} passed)</h3>
      ${ex.tests.length ? `<table><thead><tr><th></th><th>Test</th><th>Suite</th></tr></thead><tbody>
        ${ex.tests.map(t => `<tr><td><span class="dot ${t.status === "passed" ? "ok" : "bad"}"></span>${esc(t.status)}</td><td class="mono">${esc(t.name)}</td><td>${esc(t.suite)}</td></tr>`).join("")}</tbody></table>`
        : `<p class="muted">No test results.</p>`}
      ${ex.tests.some(t => t.message) ? `<details><summary class="muted">Failure messages</summary><pre>${esc(ex.tests.filter(t => t.message).map(t => `${t.name}\n${t.message}`).join("\n\n"))}</pre></details>` : ""}
      <h3>Git diff</h3>${diffHtml(ex.git_diff)}
      <h3>Execution logs</h3><pre>${esc(ex.logs || "—")}</pre>
      <h3>Reviewer feedback</h3>
      ${ex.feedback.length ? ex.feedback.map(f => `<p><b>${esc(f.verdict || "comment")}</b> <span class="muted">${esc(f.reviewer)}</span><br>${esc(f.comment)}${f.override_category ? `<br><span class="muted">override: ${esc(f.override_category)} → ${f.override_score} — ${esc(f.explanation)}</span>` : ""}</p>`).join("") : `<p class="muted">None yet.</p>`}
      <form class="review-form" id="reviewForm">
        <h3 style="margin:0">Add human review</h3>
        <label>Reviewer<input name="reviewer" placeholder="your name"></label>
        <label>Verdict<select name="verdict"><option value="">—</option><option>accepted</option><option>rejected</option></select></label>
        <label>Comment<textarea name="comment" rows="3"></textarea></label>
        <div class="form-grid">
          <label>Override category<input name="override_category" placeholder="e.g. quality"></label>
          <label>Override score<input name="override_score" type="number" step="0.1" placeholder="stored separately"></label>
        </div>
        <label>Override explanation<input name="explanation"></label>
        <button class="btn primary" type="submit">Save review</button>
        <p class="form-msg" id="reviewMsg"></p>
      </form>
      <p style="margin-top:14px"><a class="btn small" href="/api/executions/${ex.id}/report">Export report (JSON)</a></p>`;
    $("#drawer").hidden = false; $("#backdrop").hidden = false;
    $("#reviewForm").addEventListener("submit", async e => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const body = Object.fromEntries(fd.entries());
      body.override_score = body.override_score === "" ? null : +body.override_score;
      try { await api(`/api/executions/${ex.id}/review`, { method: "POST", body: JSON.stringify(body) });
        $("#reviewMsg").textContent = "Saved — stored separately from the automatic score."; openExecution(ex.id);
      } catch (err) { $("#reviewMsg").textContent = err.message; }
    });
  } catch (e) { toast(e.message); }
}
function closeDrawer() { $("#drawer").hidden = true; $("#backdrop").hidden = true; }
$("#drawerClose").addEventListener("click", closeDrawer);
$("#backdrop").addEventListener("click", closeDrawer);
document.addEventListener("keydown", e => { if (e.key === "Escape") closeDrawer(); });

/* ---------- boot ---------- */
(async function init() {
  try {
    state.tasks = await api("/api/tasks");
    fillTaskSelects();
    await loadProviders();
    await loadOverview();
  } catch (e) { toast(e.message); }
})();
