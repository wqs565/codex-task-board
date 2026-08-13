let board = null;

const els = {
  summary: document.getElementById("summary"),
  cards: document.getElementById("cards"),
  warnings: document.getElementById("warnings"),
  generatedAt: document.getElementById("generatedAt"),
  search: document.getElementById("search"),
  statusFilter: document.getElementById("statusFilter"),
  repoFilter: document.getElementById("repoFilter"),
  dirtyOnly: document.getElementById("dirtyOnly"),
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
    ["Total", s.total ?? 0],
    ["Dirty", s.dirty ?? 0],
    ["Active", s.active ?? 0],
    ["Review", s.review ?? 0],
    ["Blocked", s.blocked ?? 0],
    ["Done", s.done ?? 0],
    ["Stale", s.stale ?? 0],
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

function populateRepos(rows) {
  const repos = Array.from(new Set(rows.map((r) => r.repo).filter(Boolean))).sort();
  const current = els.repoFilter.value;
  els.repoFilter.innerHTML =
    `<option value="">All repos</option>` +
    repos.map((r) => `<option value="${escapeAttr(r)}">${escapeHtml(r)}</option>`).join("");
  if (repos.includes(current)) els.repoFilter.value = current;
}

function filteredRows() {
  const q = els.search.value.trim().toLowerCase();
  const status = els.statusFilter.value;
  const repo = els.repoFilter.value;
  const dirtyOnly = els.dirtyOnly.checked;
  return (board.worktrees || []).filter((item) => {
    if (status && item.inferred_status !== status) return false;
    if (repo && item.repo !== repo) return false;
    if (dirtyOnly && !item.dirty) return false;
    if (!q) return true;
    const hay = [
      item.repo,
      item.branch,
      item.path,
      item.feature_guess,
      item.task?.id,
      item.task?.title,
      item.task?.notes,
      ...(item.thread_matches || []).map((t) => t.title),
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
    return hay.includes(q);
  });
}

function renderCards() {
  const rows = filteredRows();
  if (!rows.length) {
    els.cards.innerHTML = `<div class="empty">No worktrees match the current filters.</div>`;
    return;
  }

  els.cards.innerHTML = rows
    .map((item) => {
      const ab = `${item.ahead ?? "-"}/${item.behind ?? "-"}`;
      const threads = (item.thread_matches || [])
        .map(
          (t) =>
            `<div class="thread-item">#${escapeHtml(t.id.slice(0, 8))} · score ${t.score} · ${escapeHtml(
              t.title || ""
            )}</div>`
        )
        .join("");
      const taskTitle = item.task?.title || item.feature_guess || item.branch;
      return `
        <article class="card">
          <div class="card-top">
            <div>
              <div class="repo">${escapeHtml(item.repo)}</div>
              <div class="branch">${escapeHtml(item.branch)}${item.detached ? " *" : ""}</div>
            </div>
            <span class="${statusClass(item.inferred_status)}">${escapeHtml(item.inferred_status)}</span>
          </div>
          <div class="meta">
            <div><strong>${escapeHtml(taskTitle)}</strong></div>
            <div>dirty: <code>${item.dirty ? item.dirty_count : 0}</code> · ahead/behind: <code>${ab}</code></div>
            <div>last: ${escapeHtml(item.last_commit_subject || "-")}</div>
            <div>${escapeHtml(item.last_commit_time || "-")}</div>
            <div class="path">${escapeHtml(item.path)}</div>
          </div>
          ${
            threads
              ? `<div class="thread"><div>Thread matches</div>${threads}</div>`
              : `<div class="thread muted">No Codex thread match</div>`
          }
          <div class="actions">
            <button class="btn btn-small" data-copy="${escapeAttr(item.path)}">Copy path</button>
            <button class="btn btn-small" data-copy="cd ${escapeAttr(item.path)}">Copy cd</button>
            <button class="btn btn-small btn-secondary" data-edit='${escapeAttr(JSON.stringify(item))}'>Edit task</button>
          </div>
        </article>`;
    })
    .join("");
}

function render() {
  els.generatedAt.textContent = `Updated ${board.generated_at || ""}`;
  renderSummary();
  renderWarnings();
  populateRepos(board.worktrees || []);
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

els.refreshBtn.addEventListener("click", () => {
  fetchBoard().catch((err) => alert(err.message));
});
els.search.addEventListener("input", renderCards);
els.statusFilter.addEventListener("change", renderCards);
els.repoFilter.addEventListener("change", renderCards);
els.dirtyOnly.addEventListener("change", renderCards);

els.cards.addEventListener("click", async (event) => {
  const target = event.target;
  if (!(target instanceof HTMLElement)) return;

  if (target.dataset.copy) {
    try {
      await navigator.clipboard.writeText(target.dataset.copy);
      target.textContent = "Copied";
      setTimeout(() => {
        target.textContent = target.dataset.copy.startsWith("cd ") ? "Copy cd" : "Copy path";
      }, 1000);
    } catch (err) {
      alert("Clipboard failed: " + err);
    }
  }

  if (target.dataset.edit) {
    const item = JSON.parse(target.dataset.edit);
    els.editPath.value = item.path || "";
    els.editId.value = item.task?.id || `${item.repo}-${item.feature_guess || item.branch}`.toLowerCase().replace(/[^a-z0-9]+/g, "-");
    els.editTitle.value = item.task?.title || item.feature_guess || item.branch || "";
    els.editRepo.value = item.repo || "";
    els.editBranch.value = item.branch || "";
    els.editStatus.value = item.task?.status || item.inferred_status || "active";
    els.editThreadId.value = item.task?.thread_id || item.thread_matches?.[0]?.id || "";
    els.editNotes.value = item.task?.notes || "";
    els.editDialog.showModal();
  }
});

els.editForm.addEventListener("submit", async (event) => {
  // only handle explicit save button default close
  if (event.submitter && event.submitter.id !== "saveBtn") return;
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
    alert(err.error || "Save failed");
    return;
  }
  els.editDialog.close();
  await fetchBoard();
});

fetchBoard().catch((err) => {
  els.cards.innerHTML = `<div class="empty">Failed to load board: ${escapeHtml(err.message)}</div>`;
});
