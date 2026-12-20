const api = {
  get: (path) => fetch(path).then((r) => r.json()),
  post: (path, body) =>
    fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined })
      .then((r) => r.json()),
};

function switchView(name) {
  document.querySelectorAll(".nav-item").forEach((el) => el.classList.toggle("active", el.dataset.view === name));
  document.querySelectorAll(".view").forEach((el) => el.classList.toggle("active", el.id === `view-${name}`));
}

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => {
    switchView(btn.dataset.view);
    refreshView(btn.dataset.view);
  });
});

function escapeHtml(str) {
  return str.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function renderDiff(diff) {
  return diff
    .split("\n")
    .map((line) => {
      const cls = line.startsWith("+") && !line.startsWith("+++") ? "add" : line.startsWith("-") && !line.startsWith("---") ? "del" : "";
      return `<span class="${cls}">${escapeHtml(line)}</span>`;
    })
    .join("\n");
}

async function loadOverview() {
  const metrics = await api.get("/api/metrics");
  const cards = [
    ["Active pages", metrics.active_pages],
    ["Obsolete pages", metrics.obsolete_pages],
    ["Expired (not yet marked)", metrics.expired_pages],
    ["Topics without a page", metrics.topics_without_pages.length],
    ["Weak-retrieval queries", metrics.weak_retrieval_queries],
    ["Pending proposals", metrics.pending_proposals],
  ];
  document.getElementById("metric-cards").innerHTML = cards
    .map(([label, value]) => `<div class="card"><div class="value">${value}</div><div class="label">${label}</div></div>`)
    .join("");
  const missing = document.getElementById("missing-topics");
  missing.innerHTML = metrics.topics_without_pages.length
    ? metrics.topics_without_pages.map((t) => `<li>${escapeHtml(t)}</li>`).join("")
    : '<li class="muted">none</li>';
}

async function loadPages() {
  const pages = await api.get("/api/pages");
  document.getElementById("pages-body").innerHTML = pages
    .map(
      (p) => `<tr>
        <td>${escapeHtml(p.topic)}</td>
        <td>${escapeHtml(p.title)}</td>
        <td class="status-${p.status}">${p.status}</td>
        <td>${p.valid_until ?? "-"}</td>
        <td>${p.last_verified}</td>
      </tr>`
    )
    .join("") || `<tr><td colspan="5" class="muted">No pages yet.</td></tr>`;
}

async function loadProposals() {
  const proposals = await api.get("/api/proposals");
  const el = document.getElementById("proposals-list");
  el.innerHTML = proposals.length
    ? proposals
        .map(
          (p) => `<div class="proposal-card" data-id="${p.id}">
            <header>
              <span class="topic">${escapeHtml(p.topic)}</span>
              <span class="action">${p.action} · source ${escapeHtml(p.source_event_id)}</span>
            </header>
            ${p.rationale ? `<p class="muted">${escapeHtml(p.rationale)}</p>` : ""}
            <div class="diff">${renderDiff(p.diff || p.rendered_page)}</div>
            <div class="row-actions">
              <button class="btn-primary approve">Approve</button>
              <button class="btn-danger reject">Reject</button>
            </div>
          </div>`
        )
        .join("")
    : '<p class="muted">No pending proposals.</p>';

  el.querySelectorAll(".approve").forEach((btn) =>
    btn.addEventListener("click", async (e) => {
      const id = e.target.closest(".proposal-card").dataset.id;
      await api.post(`/api/proposals/${id}/approve`);
      loadProposals();
      loadOverview();
    })
  );
  el.querySelectorAll(".reject").forEach((btn) =>
    btn.addEventListener("click", async (e) => {
      const id = e.target.closest(".proposal-card").dataset.id;
      await api.post(`/api/proposals/${id}/reject`);
      loadProposals();
      loadOverview();
    })
  );
}

document.getElementById("ingest-submit").addEventListener("click", async () => {
  const raw = document.getElementById("ingest-input").value;
  const out = document.getElementById("ingest-result");
  try {
    const event = JSON.parse(raw);
    out.textContent = "Running update agent…";
    const res = await api.post("/api/ingest", { event });
    out.textContent = res.agent_output ?? JSON.stringify(res, null, 2);
  } catch (err) {
    out.textContent = `Error: ${err.message}`;
  }
});

document.getElementById("search-submit").addEventListener("click", async () => {
  const query = document.getElementById("search-input").value.trim();
  if (!query) return;
  const results = await api.post("/api/search", { query, k: 8 });
  const el = document.getElementById("search-results");
  el.innerHTML = results.length
    ? results
        .map(
          (r) => `<div class="proposal-card">
            <header><span class="topic">${escapeHtml(r.topic)}</span><span class="action">score ${r.score.toFixed(2)}</span></header>
            <p class="muted">${escapeHtml(r.snippet)}</p>
          </div>`
        )
        .join("")
    : '<p class="muted">No matches.</p>';
});

function refreshView(name) {
  if (name === "overview") loadOverview();
  if (name === "pages") loadPages();
  if (name === "proposals") loadProposals();
}

async function checkHealth() {
  const dot = document.getElementById("conn-dot");
  const label = document.getElementById("conn-label");
  try {
    await api.get("/api/metrics");
    dot.className = "dot ok";
    label.textContent = "connected";
  } catch {
    dot.className = "dot err";
    label.textContent = "offline";
  }
}

checkHealth();
loadOverview();
setInterval(checkHealth, 15000);
