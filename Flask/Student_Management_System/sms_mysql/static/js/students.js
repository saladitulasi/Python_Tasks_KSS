// Students page: load, search, add, edit and delete using fetch.
// Use the same host name as the page (localhost or 127.0.0.1).
const API = `http://${location.hostname}:8000/students`;
const $ = (id) => document.getElementById(id);
const form = $("form"), modal = $("modal");
let editingId = null;   // null means we are adding
let timer, latest = 0;

// Send a request and turn every failure into a readable Error.
async function api(url, options = {}) {
  let res;
  try {
    res = await fetch(url, { headers: { "Content-Type": "application/json" }, ...options });
  } catch {
    throw new Error("Can’t reach the server. Check that the API is running on port 8000.");
  }
  if (res.status === 204) return null;
  const body = await res.json().catch(() => null);
  if (res.ok) return body;

  const detail = body?.detail;
  let message = "Something went wrong on the server. Please try again.";
  if (Array.isArray(detail))        // validation errors (422)
    message = detail.map((e) => `${e.loc.at(-1).replace("_", " ")}: ${e.msg}`).join("\n");
  else if (detail?.message) message = detail.message;
  else if (typeof detail === "string") message = detail;
  const error = new Error(message);
  error.code = detail?.code;
  throw error;
}

// Build a table cell. textContent keeps user data from running as HTML.
function cell(text) {
  const td = document.createElement("td");
  td.textContent = text;
  return td;
}

function iconButton(icon, label, className, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `icon ${className}`;
  button.textContent = icon;
  button.title = label;
  button.setAttribute("aria-label", label);
  button.addEventListener("click", onClick);
  return button;
}

async function load() {
  const request = ++latest;   // ignore replies from older searches
  $("status").textContent = "Loading…";
  try {
    const students = await api(`${API}?search=${encodeURIComponent($("search").value)}`);
    if (request !== latest) return;
    $("rows").replaceChildren(...students.map((s) => {
      const tr = document.createElement("tr");
      const name = `${s.first_name} ${s.last_name}`;
      tr.append(...[s.id, name, s.email, s.age, s.gender, s.department, s.class_group, s.languages].map(cell));
      const actions = cell("");
      actions.append(
        iconButton("✏️", `Edit ${name}`, "edit", () => openModal(s)),
        iconButton("🗑️", `Delete ${name}`, "delete", () => remove(s.id, name)));
      tr.append(actions);
      return tr;
    }));
    $("status").textContent = students.length ? `Students shown: ${students.length}` : "No students found. Try another name or add one.";
  } catch (error) {
    if (request === latest) $("status").textContent = error.message;
  }
}

function openModal(student) {
  form.reset();
  $("errors").textContent = "";
  editingId = student?.id ?? null;
  $("modal-title").textContent = student ? "Edit student" : "Add student";
  if (student)
    for (const field of form.querySelectorAll("[name]")) field.value = student[field.name];
  modal.showModal();
}

async function submit(allowSameName = false) {
  const data = Object.fromEntries(new FormData(form));
  const missing = [...form.querySelectorAll("[required]")].filter((f) => !f.value.trim() || !f.checkValidity());
  if (missing.length) {
    $("errors").textContent = "Please check: " + missing.map((f) => f.name.replace("_", " ")).join(", ");
    missing[0].focus();
    return;
  }
  data.age = Number(data.age);
  const url = (editingId ? `${API}/${editingId}` : API) + (allowSameName ? "?allow_same_name=true" : "");
  $("save").disabled = true;
  try {
    await api(url, { method: editingId ? "PUT" : "POST", body: JSON.stringify(data) });
    modal.close();
    load();
  } catch (error) {
    // Same name but new email: ask the user, then send again.
    if (error.code === "name" && confirm(`${error.message} Save anyway?`)) return await submit(true);
    $("errors").textContent = error.message;
  } finally {
    $("save").disabled = false;
  }
}

async function remove(id, name) {
  if (!confirm(`Delete ${name}? This can’t be undone.`)) return;
  try {
    await api(`${API}/${id}`, { method: "DELETE" });
    load();
  } catch (error) {
    $("status").textContent = error.message;
  }
}

$("search").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(load, 300); });
$("add").addEventListener("click", () => openModal());
$("cancel").addEventListener("click", () => modal.close());
form.addEventListener("submit", (event) => { event.preventDefault(); submit(); });
load();
