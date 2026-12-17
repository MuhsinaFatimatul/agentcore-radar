(function () {
"use strict";

const LEVELS = [
  { name: "Explorer", min: 0 },
  { name: "Practitioner", min: 20 },
  { name: "Specialist", min: 50 },
  { name: "Expert", min: 100 },
  { name: "AgentCore Sensei", min: 200 },
];

const ENCOURAGING = [
  "Partners in 5 continents learn AgentCore from you. Stay one release ahead.",
  "Every item you absorb makes the next workshop sharper.",
  "Your workshop attendees are counting on you to know this stuff.",
  "Knowledge compounds. Each item today pays off in the next session.",
  "The best instructors stay curious. Keep reading.",
  "One step closer to mastering the full AgentCore stack.",
  "You're building expertise that your partners can't Google.",
  "The difference between good and great is staying current.",
];

const PRESETS = {
  everything: null,
  lab: ["Lab Impact", "New Capabilities", "Ops & Observability", "runtime", "memory", "gateway", "identity", "strands_agents", "agentcore_cli"],
  new: ["New Capabilities", "Lab Impact", "Connectors & Integrations"],
  qa: ["Experiences & Drawbacks", "Alternatives", "Security/Identity/Policy", "Lab Impact"],
};

let items = [];
let curriculum = {};
let state = { checked: {}, starred: {}, focus: null, lastVisit: null, workshops: [], weeklyGoal: 15, showUnfocused: true, gistToken: "", gistId: "" };
let currentTab = "feed";
let searchQuery = "";
let activeFilters = { category: null, sourceType: null, minImportance: 0, unreadOnly: false, starredOnly: false };
let selectedItemIdx = -1;

// Storage
function loadState() {
  try {
    const raw = localStorage.getItem("agentcore-radar-state");
    if (raw) Object.assign(state, JSON.parse(raw));
  } catch (e) { console.warn("Failed to load state", e); }
}

function saveState() {
  try {
    localStorage.setItem("agentcore-radar-state", JSON.stringify(state));
  } catch (e) { console.warn("Failed to save state", e); }
}

// Data loading
async function loadData() {
  try {
    const [itemsResp, currResp] = await Promise.all([
      fetch("data/items.json").then(r => r.ok ? r.json() : []),
      fetch("data/curriculum.json").then(r => r.ok ? r.json() : {}),
    ]);
    items = itemsResp;
    curriculum = currResp;
  } catch (e) {
    console.warn("Failed to load data", e);
    items = [];
    curriculum = {};
  }
}

// Focus
function isInFocus(categoryOrGroup) {
  if (!state.focus) return true;
  return state.focus.includes(categoryOrGroup);
}

function isItemInFocus(item) {
  if (!state.focus) return true;
  if (item.category && state.focus.includes(item.category)) return true;
  if (item.is_lab_impact && state.focus.includes("Lab Impact")) return true;
  return false;
}

function getAllTopics() {
  const cats = new Set();
  items.forEach(i => { if (i.category) cats.add(i.category); });
  const groups = Object.keys(curriculum.groups || {});
  return { categories: [...cats], groups };
}

function renderFocusModal() {
  const { categories, groups } = getAllTopics();
  const grid = document.getElementById("focus-grid");
  grid.innerHTML = "";

  const allTopics = [
    ...categories.map(c => ({ id: c, label: c, type: "category", count: items.filter(i => i.category === c).length })),
    ...groups.map(g => ({ id: g, label: (curriculum.groups[g] || {}).title || g, type: "curriculum", count: ((curriculum.groups[g] || {}).items || []).length })),
  ];

  allTopics.forEach(t => {
    const card = document.createElement("div");
    card.className = "focus-card" + (isInFocus(t.id) ? " selected" : "");
    card.dataset.topic = t.id;
    card.innerHTML = `<h3>${esc(t.label)}</h3><div class="desc">${t.type}</div><div class="item-count">${t.count} items</div>`;
    card.onclick = () => card.classList.toggle("selected");
    grid.appendChild(card);
  });

  document.querySelectorAll(".preset-btn").forEach(btn => {
    btn.onclick = () => {
      const preset = PRESETS[btn.dataset.preset];
      grid.querySelectorAll(".focus-card").forEach(card => {
        if (!preset) {
          card.classList.add("selected");
        } else {
          card.classList.toggle("selected", preset.includes(card.dataset.topic));
        }
      });
    };
  });

  document.getElementById("focus-modal").classList.add("visible");
}

// Rendering
function renderHero() {
  const hour = new Date().getHours();
  let greeting = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  document.getElementById("greeting").textContent = greeting;
  document.getElementById("encouraging").textContent = ENCOURAGING[new Date().getDate() % ENCOURAGING.length];

  const focusItems = items.filter(isItemInFocus);
  const checked = focusItems.filter(i => state.checked[i.id]).length;
  const total = focusItems.length;
  const pct = total > 0 ? Math.round((checked / total) * 100) : 0;

  const circumference = 2 * Math.PI * 42;
  const offset = circumference - (pct / 100) * circumference;
  document.getElementById("progress-circle").style.strokeDashoffset = offset;
  document.getElementById("progress-pct").textContent = pct + "%";

  const weekChecked = getWeeklyChecked();
  const streak = getStreak();
  const totalChecked = Object.keys(state.checked).length;
  const level = LEVELS.slice().reverse().find(l => totalChecked >= l.min) || LEVELS[0];

  const readiness = getReadiness();
  const allChecked = Object.keys(state.checked).length;

  document.getElementById("stats-row").innerHTML = `
    <div class="stat-card"><div class="stat-value">${weekChecked}/${state.weeklyGoal}</div><div class="stat-label">This Week</div></div>
    <div class="stat-card"><div class="stat-value">${streak}</div><div class="stat-label">Day Streak</div></div>
    <div class="stat-card"><div class="stat-value">${readiness}%</div><div class="stat-label">Readiness</div></div>
    <div class="stat-card"><div class="stat-value">${checked}/${total}</div><div class="stat-label">Focus${state.focus ? ` · All: ${allChecked}/${items.length}` : ""}</div></div>
  `;

  document.getElementById("level-badge").innerHTML = `<span class="badge badge-level">${level.name}</span>`;
}

function renderFilters() {
  const cats = {};
  items.forEach(i => { const c = i.category || "Uncategorized"; cats[c] = (cats[c] || 0) + 1; });
  const el = document.getElementById("filters");
  el.innerHTML = `
    <span class="filter-chip ${!activeFilters.category ? 'active' : ''}" data-cat="">All</span>
    ${Object.entries(cats).map(([c, n]) => `<span class="filter-chip ${activeFilters.category === c ? 'active' : ''}" data-cat="${esc(c)}">${esc(c)}<span class="count">${n}</span></span>`).join("")}
    <span style="margin-left:auto;"></span>
    <span class="filter-chip ${activeFilters.unreadOnly ? 'active' : ''}" data-filter="unread">Unread</span>
    <span class="filter-chip ${activeFilters.starredOnly ? 'active' : ''}" data-filter="starred">Starred</span>
  `;

  el.querySelectorAll("[data-cat]").forEach(chip => {
    chip.onclick = () => { activeFilters.category = chip.dataset.cat || null; renderAll(); };
  });
  el.querySelector("[data-filter='unread']").onclick = () => { activeFilters.unreadOnly = !activeFilters.unreadOnly; renderAll(); };
  el.querySelector("[data-filter='starred']").onclick = () => { activeFilters.starredOnly = !activeFilters.starredOnly; renderAll(); };
}

function renderFeed() {
  const container = document.getElementById("feed-sections");
  container.innerHTML = "";

  let filtered = items.filter(i => {
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const text = `${i.title} ${i.summary || ""} ${i.source} ${(i.tags || []).join(" ")}`.toLowerCase();
      if (!text.includes(q)) return false;
    }
    if (activeFilters.category && i.category !== activeFilters.category) return false;
    if (activeFilters.unreadOnly && state.checked[i.id]) return false;
    if (activeFilters.starredOnly && !state.starred[i.id]) return false;
    if (activeFilters.minImportance && (i.importance || 0) < activeFilters.minImportance) return false;
    return true;
  });

  // Lab impact first
  const labImpact = filtered.filter(i => i.is_lab_impact);
  const rest = filtered.filter(i => !i.is_lab_impact);

  // Group by category
  const groups = {};
  rest.forEach(i => {
    const cat = i.category || "Uncategorized";
    (groups[cat] = groups[cat] || []).push(i);
  });

  // Sort: in-focus first
  const sortedCats = Object.keys(groups).sort((a, b) => {
    const aFocus = isInFocus(a) ? 0 : 1;
    const bFocus = isInFocus(b) ? 0 : 1;
    return aFocus - bFocus || a.localeCompare(b);
  });

  // New count
  const newSinceVisit = state.lastVisit ? items.filter(i => i.collected_at && new Date(i.collected_at) > new Date(state.lastVisit)).length : items.length;
  const newFocused = state.lastVisit ? items.filter(i => isItemInFocus(i) && i.collected_at && new Date(i.collected_at) > new Date(state.lastVisit)).length : 0;
  const newEl = document.getElementById("new-count");
  if (newSinceVisit > 0) {
    newEl.innerHTML = `<span class="new-badge">New</span> ${newFocused} in focus · ${newSinceVisit - newFocused} outside focus since last visit`;
  } else {
    newEl.textContent = "";
  }

  if (labImpact.length > 0) {
    container.appendChild(renderSection("Lab Impact", labImpact, true));
  }

  sortedCats.forEach(cat => {
    const inFocus = isInFocus(cat);
    const collapsed = !inFocus;
    container.appendChild(renderSection(cat, groups[cat], false, inFocus, collapsed));
  });
}

function renderSection(title, sectionItems, isLabImpact, inFocus = true, startCollapsed = false) {
  const section = document.createElement("div");
  section.className = "section";

  const checkedCount = sectionItems.filter(i => state.checked[i.id]).length;
  const header = document.createElement("div");
  header.className = "section-header";
  header.innerHTML = `
    <h2>${isLabImpact ? '<span style="color:var(--danger)">🚨</span> ' : ""}${esc(title)}
      <span class="count">${checkedCount}/${sectionItems.length}</span>
      ${!inFocus ? '<span class="badge badge-unfocused">Not in focus</span>' : ""}
    </h2>
    <span class="chevron ${startCollapsed ? 'collapsed' : ''}">▼</span>
  `;

  const itemsDiv = document.createElement("div");
  itemsDiv.className = "section-items";
  itemsDiv.style.display = startCollapsed ? "none" : "block";

  sectionItems.sort((a, b) => (b.importance || 0) - (a.importance || 0));
  sectionItems.forEach(i => itemsDiv.appendChild(renderItem(i, inFocus)));

  header.onclick = () => {
    const chevron = header.querySelector(".chevron");
    const visible = itemsDiv.style.display !== "none";
    itemsDiv.style.display = visible ? "none" : "block";
    chevron.classList.toggle("collapsed", visible);
  };

  section.appendChild(header);
  section.appendChild(itemsDiv);
  return section;
}

function renderItem(item, inFocus = true) {
  const itemInFocus = inFocus && isItemInFocus(item);
  const checked = !!state.checked[item.id];
  const starred = !!state.starred[item.id];
  const isNew = state.lastVisit && item.collected_at && new Date(item.collected_at) > new Date(state.lastVisit);

  const el = document.createElement("div");
  el.className = `item ${checked ? "checked" : ""} ${!itemInFocus ? "unfocused" : ""}`;
  el.dataset.id = item.id;

  const dots = Array.from({ length: 5 }, (_, i) =>
    `<span class="importance-dot ${i < (item.importance || 0) ? "" : "empty"}"></span>`
  ).join("");

  el.innerHTML = `
    <div class="item-checkbox ${checked ? 'checked' : ''}" role="checkbox" aria-checked="${checked}" aria-label="Mark as read" ${!itemInFocus ? 'aria-disabled="true"' : ""}></div>
    <div class="item-body">
      <div class="item-title">
        ${isNew ? '<span class="new-badge">new</span> ' : ""}
        <a href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">${esc(item.title)}</a>
      </div>
      <div class="item-meta">
        <span>${esc(item.source)}</span>
        <span>${item.published_at ? new Date(item.published_at).toLocaleDateString("en-US", { month: "short", day: "numeric" }) : "recent"}</span>
        <span class="importance-dots">${dots}</span>
        ${item.workshop_use ? `<span class="badge badge-use">${esc(item.workshop_use)}</span>` : ""}
        ${item.is_lab_impact ? '<span class="badge badge-impact">lab impact</span>' : ""}
        ${!itemInFocus ? '<span class="badge badge-unfocused">Not in focus</span>' : ""}
      </div>
      ${item.summary ? `<div class="item-summary">${esc(item.summary)}</div>` : ""}
      ${item.why_it_matters ? `<div class="item-why">${esc(item.why_it_matters)}</div>` : ""}
      ${item.lab_impact_detail ? `<div class="item-why" style="color:var(--danger);">${esc(item.lab_impact_detail)}</div>` : ""}
    </div>
    <div class="item-actions">
      <button class="star-btn ${starred ? 'active' : ''}" title="Star for workshop pack" aria-label="Star">⭐</button>
      ${!itemInFocus ? '<button class="focus-btn" title="Add to focus" aria-label="Add to focus">+</button>' : ""}
    </div>
  `;

  el.querySelector(".item-checkbox").onclick = () => toggleCheck(item.id, el);
  el.querySelector(".star-btn").onclick = () => toggleStar(item.id, el);
  const focusBtn = el.querySelector(".focus-btn");
  if (focusBtn) focusBtn.onclick = () => addItemToFocus(item);

  return el;
}

function renderCurriculum() {
  const container = document.getElementById("curriculum-sections");
  container.innerHTML = "";
  const groups = curriculum.groups || {};

  Object.entries(groups).forEach(([key, group]) => {
    const inFocus = isInFocus(key);
    const section = document.createElement("div");
    section.className = "section";

    const groupItems = group.items || [];
    const checkedCount = groupItems.filter((_, i) => state.checked[`cur-${key}-${i}`]).length;

    const header = document.createElement("div");
    header.className = "section-header";
    header.innerHTML = `
      <h2>${esc(group.title || key)} <span class="count">${checkedCount}/${groupItems.length}</span>
        ${!inFocus ? '<span class="badge badge-unfocused">Not in focus</span>' : ""}
      </h2>
      <span class="chevron ${!inFocus ? 'collapsed' : ''}">▼</span>
    `;

    const itemsDiv = document.createElement("div");
    itemsDiv.className = "section-items";
    itemsDiv.style.display = !inFocus ? "none" : "block";

    groupItems.forEach((gi, i) => {
      const id = `cur-${key}-${i}`;
      const checked = !!state.checked[id];
      const el = document.createElement("div");
      el.className = `item ${checked ? "checked" : ""} ${!inFocus ? "unfocused" : ""}`;
      el.innerHTML = `
        <div class="item-checkbox ${checked ? 'checked' : ''}" role="checkbox" aria-checked="${checked}" ${!inFocus ? 'aria-disabled="true"' : ""}></div>
        <div class="item-body">
          <div class="item-title"><a href="${esc(gi.url || '#')}" target="_blank" rel="noopener noreferrer">${esc(gi.title)}</a></div>
        </div>
      `;
      el.querySelector(".item-checkbox").onclick = () => toggleCheck(id, el);
      itemsDiv.appendChild(el);
    });

    header.onclick = () => {
      const chevron = header.querySelector(".chevron");
      const visible = itemsDiv.style.display !== "none";
      itemsDiv.style.display = visible ? "none" : "block";
      chevron.classList.toggle("collapsed", visible);
    };

    section.appendChild(header);
    section.appendChild(itemsDiv);
    container.appendChild(section);
  });
}

function renderPack() {
  const container = document.getElementById("pack-items");
  const starred = items.filter(i => state.starred[i.id]);
  if (!starred.length) {
    container.innerHTML = '<p style="color:var(--text-muted);font-size:0.9rem;">No starred items yet. Star items with ⭐ to build your workshop pack.</p>';
    return;
  }
  container.innerHTML = "";
  starred.forEach(i => container.appendChild(renderItem(i)));
}

function renderWorkshops() {
  const ws = state.workshops || [];
  const totalAttendees = ws.reduce((s, w) => s + (w.attendees || 0), 0);
  const countries = new Set(ws.map(w => w.city).filter(Boolean));

  document.getElementById("workshop-stats").innerHTML = ws.length > 0 ? `
    <div class="workshop-stat"><strong>${ws.length}</strong> workshops</div>
    <div class="workshop-stat"><strong>${countries.size}</strong> locations</div>
    <div class="workshop-stat"><strong>${totalAttendees}</strong> partners trained</div>
  ` : '<p style="color:var(--text-muted);font-size:0.85rem;">No workshops logged yet.</p>';

  const list = document.getElementById("workshop-list");
  list.innerHTML = ws.map(w => `
    <div style="padding:6px 0;border-bottom:1px solid var(--border-light);font-size:0.85rem;">
      <strong>${esc(w.date)}</strong> · ${esc(w.city)} · ${esc(w.partner)} · ${w.attendees} attendees
    </div>
  `).join("");
}

// Actions
function toggleCheck(id, el) {
  if (el && el.classList.contains("unfocused")) return;
  if (state.checked[id]) {
    delete state.checked[id];
  } else {
    state.checked[id] = new Date().toISOString();
    celebrate();
    checkMilestones();
  }
  saveState();
  renderAll();
}

function toggleStar(id, el) {
  state.starred[id] = !state.starred[id];
  if (!state.starred[id]) delete state.starred[id];
  saveState();
  renderAll();
}

function addItemToFocus(item) {
  if (!state.focus) state.focus = [];
  if (item.category && !state.focus.includes(item.category)) {
    state.focus.push(item.category);
  }
  saveState();
  renderAll();
}

function celebrate() {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const el = document.getElementById("celebration");
  const emojis = ["🎯", "✅", "💪", "🔥", "⚡"];
  el.textContent = emojis[Math.floor(Math.random() * emojis.length)];
  el.classList.remove("show");
  void el.offsetWidth;
  el.classList.add("show");
}

function checkMilestones() {
  const total = Object.keys(state.checked).length;
  const level = LEVELS.slice().reverse().find(l => total >= l.min);
  const prevTotal = total - 1;
  const prevLevel = LEVELS.slice().reverse().find(l => prevTotal >= l.min);
  if (level && prevLevel && level.name !== prevLevel.name) {
    const el = document.getElementById("celebration");
    el.textContent = `🏆 ${level.name}!`;
    el.classList.remove("show");
    void el.offsetWidth;
    el.classList.add("show");
  }
}

// Helpers
function getWeeklyChecked() {
  const now = new Date();
  const weekStart = new Date(now);
  weekStart.setDate(now.getDate() - now.getDay());
  weekStart.setHours(0, 0, 0, 0);
  return Object.values(state.checked).filter(d => new Date(d) >= weekStart).length;
}

function getStreak() {
  const dates = new Set(Object.values(state.checked).map(d => new Date(d).toDateString()));
  let streak = 0;
  const today = new Date();
  for (let i = 0; i < 365; i++) {
    const d = new Date(today);
    d.setDate(today.getDate() - i);
    if (dates.has(d.toDateString())) streak++;
    else if (i > 0) break;
  }
  return streak;
}

function getReadiness() {
  const thirtyDaysAgo = new Date();
  thirtyDaysAgo.setDate(thirtyDaysAgo.getDate() - 30);
  const highImp = items.filter(i => isItemInFocus(i) && (i.importance || 0) >= 4 && i.published_at && new Date(i.published_at) >= thirtyDaysAgo);
  const highChecked = highImp.filter(i => state.checked[i.id]).length;

  const groups = curriculum.groups || {};
  let curTotal = 0, curChecked = 0;
  Object.entries(groups).forEach(([key, group]) => {
    if (!isInFocus(key)) return;
    (group.items || []).forEach((_, i) => {
      curTotal++;
      if (state.checked[`cur-${key}-${i}`]) curChecked++;
    });
  });

  const feedPct = highImp.length > 0 ? highChecked / highImp.length : 1;
  const curPct = curTotal > 0 ? curChecked / curTotal : 0;
  return Math.round(((feedPct + curPct) / 2) * 100);
}

function esc(s) {
  if (!s) return "";
  const div = document.createElement("div");
  div.appendChild(document.createTextNode(s));
  return div.innerHTML;
}

// Theme
function initTheme() {
  const saved = localStorage.getItem("radar-theme");
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  const theme = saved || (prefersDark ? "dark" : "light");
  document.documentElement.dataset.theme = theme;
  document.getElementById("btn-theme").textContent = theme === "dark" ? "Light" : "Dark";
}

// Tabs
function switchTab(tab) {
  currentTab = tab;
  document.querySelectorAll(".tab").forEach(t => t.classList.toggle("active", t.dataset.tab === tab));
  document.querySelectorAll(".tab-content").forEach(t => t.classList.toggle("active", t.id === `tab-${tab}`));
  if (tab === "pack") renderPack();
  if (tab === "workshops") renderWorkshops();
}

// Keyboard
function initKeyboard() {
  document.addEventListener("keydown", e => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
    if (e.key === "/") { e.preventDefault(); document.getElementById("search").focus(); }
    if (e.key === "j" || e.key === "k") {
      const allItems = document.querySelectorAll(`#tab-${currentTab} .item`);
      if (!allItems.length) return;
      if (e.key === "j") selectedItemIdx = Math.min(selectedItemIdx + 1, allItems.length - 1);
      if (e.key === "k") selectedItemIdx = Math.max(selectedItemIdx - 1, 0);
      allItems.forEach(i => i.style.outline = "");
      allItems[selectedItemIdx].style.outline = `2px solid var(--accent)`;
      allItems[selectedItemIdx].scrollIntoView({ block: "nearest" });
    }
    if (e.key === "x" && selectedItemIdx >= 0) {
      const allItems = document.querySelectorAll(`#tab-${currentTab} .item`);
      if (allItems[selectedItemIdx]) {
        const id = allItems[selectedItemIdx].dataset.id;
        if (id) toggleCheck(id, allItems[selectedItemIdx]);
      }
    }
    if (e.key === "s" && selectedItemIdx >= 0) {
      const allItems = document.querySelectorAll(`#tab-${currentTab} .item`);
      if (allItems[selectedItemIdx]) {
        const id = allItems[selectedItemIdx].dataset.id;
        if (id) toggleStar(id, allItems[selectedItemIdx]);
      }
    }
  });
}

// Export/Import
function exportProgress() {
  const data = JSON.stringify(state, null, 2);
  const blob = new Blob([data], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "agentcore-radar-progress.json";
  a.click();
  URL.revokeObjectURL(url);
}

function importProgress(file) {
  const reader = new FileReader();
  reader.onload = () => {
    try {
      const data = JSON.parse(reader.result);
      Object.assign(state, data);
      saveState();
      renderAll();
    } catch (e) { alert("Invalid JSON file"); }
  };
  reader.readAsText(file);
}

function copyFocusYaml() {
  if (!state.focus) {
    navigator.clipboard.writeText("categories: []\n# No focus set - all categories included");
    return;
  }
  const yaml = `categories:\n${state.focus.map(f => `  - "${f}"`).join("\n")}`;
  navigator.clipboard.writeText(yaml);
}

function copyPackMarkdown() {
  const starred = items.filter(i => state.starred[i.id]);
  if (!starred.length) return;
  const md = starred.map(i => `- [${i.title}](${i.url})\n  ${i.summary || ""}`).join("\n\n");
  navigator.clipboard.writeText(`# My Next Workshop Pack\n\n${md}`);
}

// Gist sync
async function syncGist() {
  const token = state.gistToken || document.getElementById("gist-token").value;
  if (!token) { alert("Enter a GitHub token with gist scope"); return; }
  state.gistToken = token;

  const headers = { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };
  const content = JSON.stringify(state, null, 2);

  try {
    if (state.gistId) {
      await fetch(`https://api.github.com/gists/${state.gistId}`, {
        method: "PATCH", headers,
        body: JSON.stringify({ files: { "agentcore-radar-progress.json": { content } } }),
      });
    } else {
      const resp = await fetch("https://api.github.com/gists", {
        method: "POST", headers,
        body: JSON.stringify({
          description: "AgentCore Radar Progress",
          public: false,
          files: { "agentcore-radar-progress.json": { content } },
        }),
      });
      const data = await resp.json();
      state.gistId = data.id;
    }
    saveState();
    alert("Synced to Gist");
  } catch (e) { alert("Gist sync failed: " + e.message); }
}

// Render all
function renderAll() {
  renderHero();
  renderFilters();
  renderFeed();
  renderCurriculum();
}

// Init
async function init() {
  loadState();
  initTheme();
  await loadData();

  const isFirstVisit = !state.lastVisit && !state.focus;
  state.lastVisit = new Date().toISOString();
  saveState();

  renderAll();
  initKeyboard();

  if (isFirstVisit && items.length > 0) {
    renderFocusModal();
  }

  // Event listeners
  document.getElementById("search").addEventListener("input", e => { searchQuery = e.target.value; renderFeed(); });
  document.querySelectorAll(".tab").forEach(t => t.addEventListener("click", () => switchTab(t.dataset.tab)));
  document.getElementById("btn-theme").addEventListener("click", () => {
    const current = document.documentElement.dataset.theme;
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("radar-theme", next);
    document.getElementById("btn-theme").textContent = next === "dark" ? "Light" : "Dark";
  });
  document.getElementById("btn-focus").addEventListener("click", () => renderFocusModal());
  document.getElementById("focus-cancel").addEventListener("click", () => document.getElementById("focus-modal").classList.remove("visible"));
  document.getElementById("focus-save").addEventListener("click", () => {
    const selected = [...document.querySelectorAll(".focus-card.selected")].map(c => c.dataset.topic);
    const all = document.querySelectorAll(".focus-card").length;
    state.focus = selected.length === all ? null : selected;
    saveState();
    document.getElementById("focus-modal").classList.remove("visible");
    renderAll();
  });
  document.getElementById("btn-settings").addEventListener("click", () => switchTab("settings"));
  document.getElementById("btn-export").addEventListener("click", exportProgress);
  document.getElementById("btn-import").addEventListener("click", () => document.getElementById("import-file").click());
  document.getElementById("import-file").addEventListener("change", e => { if (e.target.files[0]) importProgress(e.target.files[0]); });
  document.getElementById("btn-copy-focus-yaml").addEventListener("click", copyFocusYaml);
  document.getElementById("btn-copy-pack").addEventListener("click", copyPackMarkdown);
  document.getElementById("btn-gist-sync").addEventListener("click", syncGist);
  document.getElementById("set-goal").addEventListener("change", e => { state.weeklyGoal = parseInt(e.target.value) || 15; saveState(); renderHero(); });
  document.getElementById("set-show-unfocused").addEventListener("change", e => { state.showUnfocused = e.target.checked; saveState(); renderAll(); });

  document.getElementById("btn-add-ws").addEventListener("click", () => {
    const date = document.getElementById("ws-date").value;
    const city = document.getElementById("ws-city").value;
    const partner = document.getElementById("ws-partner").value;
    const attendees = parseInt(document.getElementById("ws-attendees").value) || 0;
    if (!date || !city) return;
    state.workshops = state.workshops || [];
    state.workshops.push({ date, city, partner, attendees });
    state.workshops.sort((a, b) => b.date.localeCompare(a.date));
    saveState();
    renderWorkshops();
    document.getElementById("ws-date").value = "";
    document.getElementById("ws-city").value = "";
    document.getElementById("ws-partner").value = "";
    document.getElementById("ws-attendees").value = "";
  });

  // Restore settings
  document.getElementById("set-goal").value = state.weeklyGoal || 15;
  document.getElementById("set-show-unfocused").checked = state.showUnfocused !== false;
  if (state.gistToken) document.getElementById("gist-token").value = state.gistToken;
}

init();
})();
