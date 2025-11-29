// Adjust this if your backend runs on a different host/port.
const API_BASE_URL = "http://localhost:8000/api/tasks";

let tasks = []; // current task list in memory
let analyzedTasks = []; // last analyzed result from backend

// DOM elements
const taskForm = document.getElementById("task-form");
const jsonInput = document.getElementById("json-input");
const loadJsonBtn = document.getElementById("load-json-btn");
const analyzeBtn = document.getElementById("analyze-btn");
const suggestBtn = document.getElementById("suggest-btn");
const strategySelect = document.getElementById("strategy");

const taskListEl = document.getElementById("task-list");
const taskListEmptyEl = document.getElementById("task-list-empty");

const analysisLoadingEl = document.getElementById("analysis-loading");
const analysisResultsEl = document.getElementById("analysis-results");

const suggestLoadingEl = document.getElementById("suggest-loading");
const suggestResultsEl = document.getElementById("suggest-results");

const inputErrorEl = document.getElementById("input-error");
const globalMessageEl = document.getElementById("global-message");

// Utility: generate an ID when user adds a task from UI
function generateTaskId() {
  return "task-" + Date.now() + "-" + Math.floor(Math.random() * 1000);
}

// Render current tasks (before analysis)
function renderTaskList() {
  taskListEl.innerHTML = "";

  if (!tasks.length) {
    taskListEmptyEl.classList.remove("hidden");
    return;
  }

  taskListEmptyEl.classList.add("hidden");

  tasks.forEach((task) => {
    const card = document.createElement("div");
    card.className = "task-card";

    const main = document.createElement("div");
    main.className = "task-main";

    const titleRow = document.createElement("div");
    titleRow.className = "task-title-row";

    const titleSpan = document.createElement("span");
    titleSpan.className = "task-title";
    titleSpan.textContent = task.title || "(Untitled task)";

    const idSpan = document.createElement("span");
    idSpan.className = "tag";
    idSpan.textContent = task.id ? `ID: ${task.id}` : "No ID";

    titleRow.appendChild(titleSpan);
    titleRow.appendChild(idSpan);

    const meta = document.createElement("div");
    meta.className = "task-meta";
    meta.innerHTML = `
      <span>Due: ${task.due_date || "–"}</span>
      <span>Hours: ${task.estimated_hours}</span>
      <span>Importance: ${task.importance}/10</span>
      <span>Deps: ${task.dependencies && task.dependencies.length ? task.dependencies.join(", ") : "None"}</span>
    `;

    main.appendChild(titleRow);
    main.appendChild(meta);

    const right = document.createElement("div");
    right.className = "task-score";
    right.innerHTML = `<span class="tag">Not analyzed</span>`;

    card.appendChild(main);
    card.appendChild(right);

    taskListEl.appendChild(card);
  });
}

// Render analysis results with strategy sorting
function renderAnalysisResults() {
  analysisResultsEl.innerHTML = "";

  if (!analyzedTasks.length) {
    analysisResultsEl.innerHTML =
      '<div class="hint">No analysis yet. Click "Analyze Tasks" to see results.</div>';
    return;
  }

  const strategy = strategySelect.value;
  let tasksToRender = [...analyzedTasks];

  if (strategy === "fastest") {
    tasksToRender.sort((a, b) => (a.estimated_hours || 0) - (b.estimated_hours || 0));
  } else if (strategy === "impact") {
    tasksToRender.sort((a, b) => (b.importance || 0) - (a.importance || 0));
  } else if (strategy === "deadline") {
    // earliest due date first, tasks with no date go last
    tasksToRender.sort((a, b) => {
      if (!a.due_date && !b.due_date) return 0;
      if (!a.due_date) return 1;
      if (!b.due_date) return -1;
      return a.due_date.localeCompare(b.due_date);
    });
  } else {
    // smart balance -> default backend score sort (already sorted by backend)
    // but we’ll sort again just in case
    tasksToRender.sort((a, b) => (b.score || 0) - (a.score || 0));
  }

  tasksToRender.forEach((task) => {
    const card = document.createElement("div");
    card.className = "task-card";

    const main = document.createElement("div");
    main.className = "task-main";

    const titleRow = document.createElement("div");
    titleRow.className = "task-title-row";

    const titleSpan = document.createElement("span");
    titleSpan.className = "task-title";
    titleSpan.textContent = task.title || "(Untitled task)";

    const priorityPill = document.createElement("span");
    const score = task.score || 0;

    let priorityClass = "priority-low";
    let priorityLabel = "Low";

    if (score >= 70) {
      priorityClass = "priority-high";
      priorityLabel = "High";
    } else if (score >= 40) {
      priorityClass = "priority-medium";
      priorityLabel = "Medium";
    }

    priorityPill.className = `priority-pill ${priorityClass}`;
    priorityPill.textContent = `${priorityLabel} • ${score.toFixed ? score.toFixed(2) : score}`;

    titleRow.appendChild(titleSpan);
    titleRow.appendChild(priorityPill);

    const meta = document.createElement("div");
    meta.className = "task-meta";
    meta.innerHTML = `
      <span>Due: ${task.due_date || "–"}</span>
      <span>Hours: ${task.estimated_hours}</span>
      <span>Importance: ${task.importance}/10</span>
      <span>Deps: ${task.dependencies && task.dependencies.length ? task.dependencies.join(", ") : "None"}</span>
    `;

    main.appendChild(titleRow);
    main.appendChild(meta);

    const right = document.createElement("div");
    right.className = "task-score";
    right.innerHTML = `<span class="tag">Score: ${score}</span>`;

    card.appendChild(main);
    card.appendChild(right);

    analysisResultsEl.appendChild(card);
  });
}

// Render suggestions (top 3 from /suggest)
function renderSuggestions(suggestions) {
  suggestResultsEl.innerHTML = "";

  if (!suggestions || !suggestions.length) {
    suggestResultsEl.innerHTML =
      '<div class="hint">No suggestions yet. Click "Suggest Top 3".</div>';
    return;
  }

  suggestions.forEach((item) => {
    const { task, explanation } = item;

    const card = document.createElement("div");
    card.className = "task-card";

    const main = document.createElement("div");
    main.className = "task-main";

    const titleRow = document.createElement("div");
    titleRow.className = "task-title-row";

    const titleSpan = document.createElement("span");
    titleSpan.className = "task-title";
    titleSpan.textContent = task.title || "(Untitled task)";

    const tag = document.createElement("span");
    tag.className = "tag";
    tag.textContent = `Score: ${task.score ?? "–"}`;

    titleRow.appendChild(titleSpan);
    titleRow.appendChild(tag);

    const meta = document.createElement("div");
    meta.className = "task-meta";
    meta.innerHTML = `
      <span>Due: ${task.due_date || "–"}</span>
      <span>Hours: ${task.estimated_hours}</span>
      <span>Importance: ${task.importance}/10</span>
      <span>Deps: ${task.dependencies && task.dependencies.length ? task.dependencies.join(", ") : "None"}</span>
    `;

    main.appendChild(titleRow);
    main.appendChild(meta);

    const explanationDiv = document.createElement("div");
    explanationDiv.className = "task-explanation";
    explanationDiv.textContent = explanation || "";

    card.appendChild(main);
    card.appendChild(explanationDiv);

    suggestResultsEl.appendChild(card);
  });
}

// --- Event handlers ---

// Add task from form
taskForm.addEventListener("submit", (e) => {
  e.preventDefault();
  inputErrorEl.textContent = "";

  const formData = new FormData(taskForm);
  const title = formData.get("title").trim();
  const dueDate = formData.get("due_date");
  const estimatedHours = parseFloat(formData.get("estimated_hours"));
  const importance = parseInt(formData.get("importance"), 10);
  const depsRaw = formData.get("dependencies").trim();

  if (!title || isNaN(estimatedHours) || isNaN(importance)) {
    inputErrorEl.textContent = "Please provide valid title, hours, and importance.";
    return;
  }

  if (importance < 1 || importance > 10) {
    inputErrorEl.textContent = "Importance must be between 1 and 10.";
    return;
  }

  const dependencies = depsRaw
    ? depsRaw.split(",").map((d) => d.trim()).filter((d) => d.length > 0)
    : [];

  const newTask = {
    id: generateTaskId(),
    title,
    due_date: dueDate || null,
    estimated_hours: estimatedHours,
    importance,
    dependencies,
  };

  tasks.push(newTask);
  taskForm.reset();
  renderTaskList();
});

// Load tasks from JSON textarea
loadJsonBtn.addEventListener("click", () => {
  inputErrorEl.textContent = "";
  let text = jsonInput.value.trim();
  if (!text) {
    inputErrorEl.textContent = "Please paste a JSON array of tasks.";
    return;
  }

  try {
    const parsed = JSON.parse(text);
    if (!Array.isArray(parsed)) {
      inputErrorEl.textContent = "JSON must be an array of task objects.";
      return;
    }

    // We trust the structure roughly; just ensure required fields exist
    tasks = parsed.map((t, idx) => ({
      id: t.id ?? `task-${idx + 1}`,
      title: t.title ?? "(Untitled)",
      due_date: t.due_date ?? null,
      estimated_hours: t.estimated_hours ?? 1,
      importance: t.importance ?? 5,
      dependencies: Array.isArray(t.dependencies) ? t.dependencies : [],
    }));

    renderTaskList();
    globalMessageEl.textContent = `Loaded ${tasks.length} tasks from JSON.`;
  } catch (err) {
    console.error(err);
    inputErrorEl.textContent = "Invalid JSON. Please check the format.";
  }
});

// Analyze tasks using backend
analyzeBtn.addEventListener("click", async () => {
  globalMessageEl.textContent = "";
  analysisResultsEl.innerHTML = "";
  suggestionResultsEl = ""; // just ensure cleared
  if (!tasks.length) {
    globalMessageEl.textContent = "Add or load at least one task before analyzing.";
    return;
  }

  analysisLoadingEl.classList.remove("hidden");

  try {
    const response = await fetch(`${API_BASE_URL}/analyze/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(tasks),
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({}));
      throw new Error(errorBody.detail || "Failed to analyze tasks.");
    }

    const data = await response.json();
    analyzedTasks = data;
    globalMessageEl.textContent = `Analyzed ${analyzedTasks.length} tasks using Smart Balance algorithm.`;
    renderAnalysisResults();
  } catch (err) {
    console.error(err);
    globalMessageEl.textContent = `Error: ${err.message}`;
  } finally {
    analysisLoadingEl.classList.add("hidden");
  }
});

// Suggest top 3 tasks using backend /suggest
suggestBtn.addEventListener("click", async () => {
  globalMessageEl.textContent = "";
  suggestResultsEl.innerHTML = "";

  if (!tasks.length) {
    globalMessageEl.textContent = "Add or load tasks before requesting suggestions.";
    return;
  }

  suggestLoadingEl.classList.remove("hidden");

  try {
    // Note: Using GET with body (works in fetch for this assignment context)
    const response = await fetch(`${API_BASE_URL}/suggest/`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(tasks),
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({}));
      throw new Error(errorBody.detail || "Failed to get suggestions.");
    }

    const data = await response.json();
    renderSuggestions(data.suggestions || []);
  } catch (err) {
    console.error(err);
    globalMessageEl.textContent = `Error: ${err.message}`;
  } finally {
    suggestLoadingEl.classList.add("hidden");
  }
});

// Re-render analysis when strategy changes
strategySelect.addEventListener("change", () => {
  renderAnalysisResults();
});

// Initial UI
renderTaskList();
renderAnalysisResults();
renderSuggestions([]);
