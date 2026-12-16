const $ = (id) => document.getElementById(id);
const tokenKey = "tasking_session_token";
const promptBox = $("prompt");
let latestTaskId = null;

function authHeaders(extra = {}) {
  const token = sessionStorage.getItem(tokenKey);
  return { ...extra, ...(token ? { Authorization: `Bearer ${token}` } : {}) };
}
async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: authHeaders({ "Content-Type": "application/json", ...(options.headers || {}) })
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
  return data;
}
function toast(message) {
  const node = $("toast");
  node.textContent = message;
  node.classList.add("show");
  window.setTimeout(() => node.classList.remove("show"), 2800);
}
function setBusy(busy) {
  $("send-button").disabled = busy;
  $("send-button").querySelector("span").textContent = busy ? "Planning…" : "Build plan";
}
function prettyStatus(status) {
  return (status || "unknown").replaceAll("_", " ");
}
function safeText(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}
function renderPlan(task) {
  latestTaskId = task.id;
  const plan = task.plan;
  $("result-section").hidden = false;
  $("result-title").textContent = plan?.summary || "Task received";
  $("result-status").textContent = prettyStatus(task.status);
  if (!plan) {
    $("plan-card").innerHTML = '<p class="plan-summary">The request is saved, but a plan is not available yet. Check provider settings and retry.</p>';
    return;
  }
  let html = `<p class="plan-summary">${safeText(plan.summary)}</p>`;
  if (plan.clarification) html += `<h3>One question</h3><p class="plan-summary">${safeText(plan.clarification)}</p>`;
  if (plan.steps?.length) html += `<h3>Suggested steps</h3><ol>${plan.steps.map(s => `<li>${safeText(s)}</li>`).join("")}</ol>`;
  if (plan.expected_outputs?.length) html += `<h3>Expected outputs</h3><ul>${plan.expected_outputs.map(s => `<li>${safeText(s)}</li>`).join("")}</ul>`;
  if (plan.risks?.length) html += `<h3>Risks and dependencies</h3><ul>${plan.risks.map(s => `<li>${safeText(s)}</li>`).join("")}</ul>`;
  html += `<p class="plan-meta">Approval required: ${plan.requires_approval ? "Yes — before any consequential action" : "Not indicated by the planner"}. No external work has been executed in this release.</p>`;
  $("plan-card").innerHTML = html;
}
function renderTasks(tasks) {
  const list = $("task-list");
  if (!tasks.length) {
    list.innerHTML = '<div class="empty-state">No tasks yet. Start with one sentence above.</div>';
    return;
  }
  list.innerHTML = tasks.map(task => `
    <article class="task-item">
      <div><p class="task-title">${safeText(task.prompt)}</p><div class="task-sub">${new Date(task.created_at).toLocaleString()}</div></div>
      <span class="task-status">${safeText(prettyStatus(task.status))}</span>
    </article>`).join("");
}
async function refreshTasks() {
  try {
    const data = await api("/api/tasks?limit=20");
    renderTasks(data.tasks || []);
  } catch (error) {
    if (error.message.includes("Authentication")) $("connection-state").classList.remove("online");
  }
}
async function sendPrompt() {
  const message = promptBox.value.trim();
  if (!message) return toast("Describe the outcome you want.");
  setBusy(true);
  try {
    const task = await api("/api/chat", { method: "POST", body: JSON.stringify({ message }) });
    renderPlan(task);
    promptBox.value = "";
    await refreshTasks();
    toast("Plan created and saved.");
  } catch (error) {
    toast(error.message);
  } finally {
    setBusy(false);
  }
}
$("send-button").addEventListener("click", sendPrompt);
promptBox.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendPrompt();
  }
});
$("refresh-button").addEventListener("click", refreshTasks);
$("settings-button").addEventListener("click", async () => {
  $("api-token").value = sessionStorage.getItem(tokenKey) || "";
  try {
    const config = await api("/api/config");
    $("config-status").textContent = `Mode: ${config.mode}. Model: ${config.model || "not configured"}. External execution: disabled.`;
  } catch (error) {
    $("config-status").textContent = error.message;
  }
  $("settings-dialog").showModal();
});
$("save-token").addEventListener("click", async () => {
  const value = $("api-token").value.trim();
  if (value) sessionStorage.setItem(tokenKey, value);
  else sessionStorage.removeItem(tokenKey);
  $("settings-dialog").close();
  await initialize();
  toast("Session settings saved.");
});

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (!SpeechRecognition) {
  $("voice-button").disabled = true;
  $("voice-button").title = "Speech recognition is not supported in this browser. Use your device keyboard microphone.";
}
$("voice-button").addEventListener("click", () => {
  if (!SpeechRecognition) return;
  const recognition = new SpeechRecognition();
  recognition.lang = navigator.language || "en-US";
  recognition.interimResults = true;
  recognition.continuous = false;
  $("voice-status").textContent = "Listening… speak your request.";
  recognition.onresult = (event) => {
    let transcript = "";
    for (let i = event.resultIndex; i < event.results.length; i++) transcript += event.results[i][0].transcript;
    promptBox.value = transcript;
  };
  recognition.onerror = () => $("voice-status").textContent = "Voice input stopped. You can type or use your keyboard microphone.";
  recognition.onend = () => $("voice-status").textContent = "";
  try { recognition.start(); } catch { $("voice-status").textContent = "Could not start voice input. Try again."; }
});

async function initialize() {
  try {
    await api("/api/health");
    const config = await api("/api/config");
    $("connection-state").innerHTML = "<i></i> Connected";
    $("connection-state").classList.add("online");
    $("config-status").textContent = `Mode: ${config.mode}. Model: ${config.model || "not configured"}. Execution: disabled.`;
    await refreshTasks();
  } catch (error) {
    $("connection-state").innerHTML = "<i></i> Setup needed";
    $("connection-state").classList.remove("online");
    if (error.message.includes("Authentication")) toast("Open settings and enter your access token.");
    else toast(error.message);
  }
}
if ("serviceWorker" in navigator) window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
initialize();
