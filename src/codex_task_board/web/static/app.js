let board = null;
let autoTimer = null;

const els = {
  summary: document.getElementById("summary"),
  cards: document.getElementById("cards"),
  warnings: document.getElementById("warnings"),
  generatedAt: document.getElementById("generatedAt"),
  search: document.getElementById("search"),
  statusFilter: document.getElementById("statusFilter"),
  repoFilter: document.getElementById("repoFilter"),
  dirtyOnly: document.getElementById("dirtyOnly"),
  multiOnly: document.getElementById("multiOnly"),
  autoRefresh: document.getElementById("autoRefresh"),
  refreshBtn: document.getElementById("refreshBtn"),
  editDialog: document.getElementById("editDialog"),
  editForm: document.getElementById("editForm"),
  editPath: document.getElementById("editPath"),
  editId: document.getElementById("editId"),
  editTitle: document.getElementById("editTitle"),
  editRepo: document.getElementById("editRepo"),
  editBranch: document.getElementById("editBranch"),
  editStatus: document.getElementById("editStatus"),
  editThreadId: document.getElementById("editThreadId"),
  editNotes: document.getElementById("editNotes"),
};

async function fetchBoard() {
  const res = await fetch("/api/board", { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to load board");
  board = await res.json();
  render();
}

function statusClass(status) {
  return `badge ${status || "unknown"}`;
}

function renderSummary() {
  const s = board.summary || {};
  const items = [
    ["Tasks", s.tasks ?? (board.tasks || []).length],
    ["Worktrees", s.total ?? 0],
    ["Dirty files", s.dirty ?? 0],
    ["Active", s.task_active ?? s.active ?? 0],
    ["Review", s.task_review ?? s.review ?? 0],
    ["Blocked", s.task_blocked ?? s.blocked ?? 0],
    ["Done", s.task_done ?? s.done ?? 0],
    ["Threads", board.codex_enabled ? "on" : "off"],
  ];
  els.summary.innerHTML = items
    .map(
      ([label, value]) => `
      <div class="item">
        <div class="label">${label}</div>
        <div class="value">${value}</div>
      </div>`
    )
    .join("");
}

function renderWarnings() {
  const warnings = board.warnings || [];
  els.warnings.innerHTML = warnings.map((w) => `<div class="warn">${escapeHtml(w)}</div>`).join("");
}

function populateRepos() {
  const repos = Array.from(
    new Set((board.tasks || []).flatMap((t) => t.repos || []).filter(Boolean))
  ).sort();
  const current = els.repoFilter.value;
  els.repoFilter.innerHTML =
    `<option value="">All repos</option>` +
    repos.map((r) => `<option value="${escapeAttr(r)}">${escapeHtml(r)}</option>`).join("");
  if (repos.includes(current)) els.repoFilter.value = current;
}

function filteredTasks() {
  const q = els.search.value.trim().toLowerCase();
  const status = els.statusFilter.value;
  const repo = els.repoFilter.value;
  const dirtyOnly = els.dirtyOnly.checked;
  const multiOnly = els.multiOnly.checked;
  return (board.tasks || []).filter((task) => {
    if (status && task.status !== status) return false;
    if (repo && !(task.repos || []).includes(repo)) return false;
    if (dirtyOnly && !(task.dirty_count > 0)) return false;
    if (multiOnly && (task.worktree_count || 0) < 2) return false;
    if (!q) return true;
    const hay = [
      task.id,
      task.title,
      task.feature_key,
      task.notes,
      ...(task.repos || []),
      ...(task.branches || []),
      ...(task.worktrees || []).map((w) => w.path),
      ...(task.thread_matches || []).map((t) => t.title),
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
    return hay.includes(q);
  });
}

function renderCards() {
  const tasks = filteredTasks();
  if (!tasks.length) {
    els.cards.innerHTML = `<div class="empty">No tasks match the current filters.</div>`;
    return;
  }

  els.cards.innerHTML = tasks
    .map((task) => {
      const repos = (task.repos || []).map((r) => `<span class="chip">${escapeHtml(r)}</span>`).join("");
      const projects = (task.worktrees || [])
        .map((item) => {
          const ab = `${item.ahead ?? "-"}/${item.behind ?? "-"}`;
          return `
            <div class="project-row">
              <div class="project-main">
                <span class="${statusClass(item.inferred_status)}">${escapeHtml(item.inferred_status)}</span>
                <div>
                  <div class="project-title">${escapeHtml(item.repo)} <code>${escapeHtml(item.branch)}${item.detached ? " *" : ""}</code></div>
                  <div class="project-meta">dirty <code>${item.dirty ? item.dirty_count : 0}</code> · a/b <code>${ab}</code> · ${escapeHtml(item.last_commit_subject || "-")}</div>
                  <div class="path">${escapeHtml(item.path)}</div>
                </div>
              </div>
              <div class="project-actions">
                <button class="btn btn-small" data-copy="${escapeAttr(item.path)}">Copy path</button>
                <button class="btn btn-small btn-secondary" data-edit='${escapeAttr(JSON.stringify({
                  path: item.path,
                  repo: item.repo,
                  branch: item.branch,
                  feature: task.feature_key,
                  task: item.task || { id: task.id, title: task.title, status: task.status, notes: task.notes, thread_id: null },
                }))}'>Edit</button>
              </div>
            </div>`;
        })
        .join("");

      const threads = (task.thread_matches || [])
        .slice(0, 3)
        .map(
          (t) =>
            `<div class="thread-item">#${escapeHtml(String(t.id).slice(0, 8))} · ${escapeHtml(t.title || "")}</div>`
        )
        .join("");

      return `
        <article class="task-card">
          <div class="card-top">
            <div>
              <div class="task-kicker">${task.worktree_count || 0} project${(task.worktree_count || 0) === 1 ? "" : "s"} · feature <code>${escapeHtml(task.feature_key || task.id)}</code></div>
              <div class="task-title">${escapeHtml(task.title || task.id)}</div>
            </div>
            <span class="${statusClass(task.status)}">${escapeHtml(task.status)}</span>
          </div>
          <div class="chip-row">${repos || '<span class="muted">No repos</span>'}</div>
          <div class="meta-line">dirty files: <code>${task.dirty_count || 0}</code> · branches: <code>${escapeHtml((task.branches || []).join(", ") || "-")}</code></div>
          <div class="project-list">${projects}</div>
          ${
            threads
              ? `<div class="thread"><div class="thread-label">Codex threads</div>${threads}</div>`
              : `<div class="thread muted">No Codex thread match</div>`
          }
        </article>`;
    })
    .join("");
}

function render() {
  els.generatedAt.textContent = `Updated ${board.generated_at || "-"} · scan ${ (board.scan_roots || []).join(", ") }`;
  renderSummary();
  renderWarnings();
  populateRepos();
  renderCards();
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function escapeAttr(value) {
  return escapeHtml(value).replaceAll("`", "&#96;");
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
  }
}

function openEdit(payload) {
  const data = typeof payload === "string" ? JSON.parse(payload) : payload;
  els.editPath.value = data.path || "";
  els.editId.value = data.task?.id || `${data.repo}-${data.feature || data.branch || "task"}`.toLowerCase().replace(/[^a-z0-9]+/g, "-");
  els.editTitle.value = data.task?.title || data.feature || data.branch || "";
  els.editRepo.value = data.repo || "";
  els.editBranch.value = data.branch || "";
  els.editStatus.value = data.task?.status || "active";
  els.editThreadId.value = data.task?.thread_id || "";
  els.editNotes.value = data.task?.notes || "";
  els.editDialog.showModal();
}

els.cards.addEventListener("click", async (event) => {
  const btn = event.target.closest("button");
  if (!btn) return;
  if (btn.dataset.copy) {
    await copyText(btn.dataset.copy);
    btn.textContent = "Copied";
    setTimeout(() => (btn.textContent = "Copy path"), 1000);
  }
  if (btn.dataset.edit) openEdit(btn.dataset.edit);
});

els.editForm.addEventListener("submit", async (event) => {
  if (event.submitter && event.submitter.value === "cancel") return;
  event.preventDefault();
  const payload = {
    id: els.editId.value.trim(),
    title: els.editTitle.value.trim(),
    repo: els.editRepo.value.trim(),
    branch: els.editBranch.value.trim(),
    path: els.editPath.value.trim(),
    status: els.editStatus.value,
    thread_id: els.editThreadId.value.trim() || null,
    notes: els.editNotes.value,
  };
  const res = await fetch("/api/tasks", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    alert(err.error || "Failed to save task");
    return;
  }
  els.editDialog.close();
  await fetchBoard();
});

function scheduleAutoRefresh() {
  if (autoTimer) clearInterval(autoTimer);
  if (!els.autoRefresh.checked) return;
  autoTimer = setInterval(() => {
    fetchBoard().catch(() => {});
  }, 15000);
}

["input", "change"].forEach((evt) => {
  els.search.addEventListener(evt, renderCards);
  els.statusFilter.addEventListener(evt, renderCards);
  els.repoFilter.addEventListener(evt, renderCards);
  els.dirtyOnly.addEventListener(evt, renderCards);
  els.multiOnly.addEventListener(evt, renderCards);
});
els.refreshBtn.addEventListener("click", () => fetchBoard());
els.autoRefresh.addEventListener("change", scheduleAutoRefresh);

fetchBoard()
  .then(scheduleAutoRefresh)
  .catch((err) => {
    els.cards.innerHTML = `<div class="empty">Failed to load board: ${escapeHtml(err.message)}</div>`;
  });
