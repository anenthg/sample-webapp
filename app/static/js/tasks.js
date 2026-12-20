// @ts-check
import { requestJson } from "./api.js";

/**
 * @typedef {{ id: number, title: string, priority: string, due_date: string | null, done: boolean }} Task
 */

const list = /** @type {HTMLUListElement} */ (document.getElementById("task-list"));
const statusEl = /** @type {HTMLElement} */ (document.getElementById("task-status"));
const template = /** @type {HTMLTemplateElement} */ (document.getElementById("task-item"));
const filterButtons = /** @type {NodeListOf<HTMLButtonElement>} */ (
  document.querySelectorAll("[data-filter]")
);
const endpoint = list.dataset.endpoint ?? "/api/tasks";

let currentFilter = "all";

/** @param {Task} task */
function renderTask(task) {
  const fragment = /** @type {DocumentFragment} */ (template.content.cloneNode(true));
  const item = /** @type {HTMLLIElement} */ (fragment.querySelector("li"));
  const checkbox = /** @type {HTMLInputElement} */ (item.querySelector(".task-toggle"));
  const title = /** @type {HTMLElement} */ (item.querySelector(".task-title"));
  const meta = /** @type {HTMLElement} */ (item.querySelector(".task-meta"));

  item.dataset.taskId = String(task.id);
  item.classList.toggle("is-done", task.done);
  checkbox.checked = task.done;
  title.textContent = task.title; // textContent only: never innerHTML with data
  meta.textContent = [task.priority, task.due_date ? `due ${task.due_date}` : ""]
    .filter(Boolean)
    .join(" · ");
  checkbox.addEventListener("change", () => toggleTask(task.id, checkbox));
  return item;
}

async function loadTasks() {
  statusEl.textContent = "Loading tasks…";
  list.setAttribute("aria-busy", "true");
  try {
    const url = currentFilter === "all" ? endpoint : `${endpoint}?status=${currentFilter}`;
    /** @type {{ tasks: Task[] }} */
    const data = await requestJson(url);
    list.replaceChildren(...data.tasks.map(renderTask));
    statusEl.textContent =
      data.tasks.length === 0 ? "No tasks here yet." : `${data.tasks.length} task(s)`;
  } catch (err) {
    statusEl.textContent = err instanceof Error ? err.message : "Could not load tasks.";
  } finally {
    list.removeAttribute("aria-busy");
  }
}

/**
 * @param {number} id
 * @param {HTMLInputElement} checkbox
 */
async function toggleTask(id, checkbox) {
  checkbox.disabled = true;
  try {
    await requestJson(`${endpoint}/${id}/toggle`, { method: "POST" });
    await loadTasks();
  } catch (err) {
    checkbox.checked = !checkbox.checked;
    statusEl.textContent = err instanceof Error ? err.message : "Could not update task.";
  } finally {
    checkbox.disabled = false;
  }
}

for (const button of filterButtons) {
  button.addEventListener("click", () => {
    currentFilter = button.dataset.filter ?? "all";
    for (const b of filterButtons) b.setAttribute("aria-pressed", String(b === button));
    void loadTasks();
  });
}

void loadTasks();
