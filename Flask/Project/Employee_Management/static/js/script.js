const API = document.body.dataset.api;
const $ = id => document.getElementById(id);
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const money = n => Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
const STATUSES = ["Present", "Absent", "Leave", "Half Day", "Vacation"];
const today = () => new Date().toLocaleDateString("en-CA"); // local YYYY-MM-DD
const fmtDate = (y, m, d) => `${y}-${String(m + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;

const ICON_EDIT = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z"/></svg>`;
const ICON_DELETE = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>`;

function toast(msg, type = "success") {
  const el = document.createElement("div");
  el.className = `toast text-bg-${type}`;
  el.innerHTML = `<div class="toast-body">${esc(msg)}</div>`;
  $("toasts").append(el);
  new bootstrap.Toast(el, { delay: 4000 }).show();
}

async function api(path, method = "GET", body) {
  let res;
  try {
    res = await fetch(API + path, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body && JSON.stringify(body) });
  } catch { throw new Error("Cannot reach the API. Check that FastAPI is running on port 8000."); }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const d = data?.detail;
    const err = new Error(Array.isArray(d) ? d.map(x => `${x.loc.at(-1)}: ${x.msg}`).join("; ") : d || "Server or database error. See the FastAPI terminal.");
    err.status = res.status;
    throw err;
  }
  return data;
}
const run = fn => async (...a) => { try { await fn(...a); } catch (e) { toast(e.message, "danger"); } };

async function allEmployees() {
  const list = [];
  for (let skip = 0; ; skip += 500) {
    const part = await api(`/employees?skip=${skip}&limit=500`);
    list.push(...part);
    if (part.length < 500) return list;
  }
}
const options = (el, items, first) => el.innerHTML = `<option value="">${first}</option>` + items.map(i => `<option value="${i.id}">${esc(i.name)}</option>`).join("");
const rows = (el, list, cols) => el.innerHTML = list.length ? list.map(r => `<tr>${cols(r).map(c => `<td>${c}</td>`).join("")}</tr>`).join("") : `<tr><td colspan="9" class="text-center text-muted py-4">No records found.</td></tr>`;
const empCols = e => [esc(e.name), esc(e.email), esc(e.phone || "-"), esc(e.department_name), esc(e.designation)];
const empDetailCols = e => [esc(e.email), esc(e.phone || "-"), esc(e.department_name), esc(e.designation), money(e.salary), e.hire_date];
const statusPill = s => `<span class="status-pill status-${s.toLowerCase().replace(/\s+/g, "-")}">${esc(s)}</span>`;
const iconButton = (act, id, icon, label, cls) => `<button type="button" class="icon-btn ${cls}" data-act="${act}" data-id="${id}" title="${label}" aria-label="${label}">${icon}</button>`;
const iconLink = (href, icon, label, cls) => `<a class="icon-btn ${cls}" href="${href}" title="${label}" aria-label="${label}">${icon}</a>`;

function modal(title, html, onDelete) {
  $("mTitle").textContent = title;
  $("mBody").innerHTML = html;
  const m = bootstrap.Modal.getOrCreateInstance($("modal"));
  $("mOk").classList.toggle("d-none", !onDelete);
  $("mOk").onclick = run(async () => { m.hide(); await onDelete(); });
  m.show();
}
const fmtTime = iso => iso ? new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "-";
const monthName = (m, y) => new Date(y, m - 1, 1).toLocaleDateString("en-IN", { month: "long", year: "numeric" });

async function resolvePortalEmpId() {
  if (document.body.dataset.empId) return document.body.dataset.empId;
  const user = document.body.dataset.user || "user";
  const emp = await api(`/portal/resolve?identifier=${encodeURIComponent(user)}`);
  document.body.dataset.empId = emp.id;
  return emp.id;
}

const confirmDelete = (path, name, reload) => modal("Confirm deletion", `Delete ${esc(name)}? This cannot be undone.`, async () => {
  toast((await api(path, "DELETE")).message);
  await reload();
});

const pages = {
  async dashboard() {
    const [emps, depts, att] = await Promise.all([allEmployees(), api("/departments"), api("/attendance")]);
    const pendingEl = $("pendingLeaves");
    const loadPendingLeaves = async () => {
      if (!pendingEl) return;
      let pending = [];
      try { pending = await api("/leaves?status=Pending"); }
      catch { pending = []; }
      pendingEl.innerHTML = pending.length
        ? pending.slice(0, 5).map(l => `
            <div class="d-flex justify-content-between align-items-center gap-2 border-bottom py-2">
              <div class="small">
                <b>${esc(l.employee_name)}</b> &middot; ${esc(l.leave_type)}<br>
                <span class="text-muted">${l.start_date} to ${l.end_date} (${l.days}d)</span>
              </div>
              <div class="d-flex gap-1">
                <button type="button" class="btn btn-sm btn-outline-success" data-leave-act="Approved" data-id="${l.id}">Approve</button>
                <button type="button" class="btn btn-sm btn-outline-danger" data-leave-act="Rejected" data-id="${l.id}">Reject</button>
              </div>
            </div>`).join("")
        : "No pending requests.";
    };
    if (pendingEl) {
      pendingEl.onclick = run(async ev => {
        const b = ev.target.closest("[data-leave-act]");
        if (!b) return;
        await api(`/leaves/${b.dataset.id}`, "PATCH", { status: b.dataset.leaveAct });
        toast(`Leave request ${b.dataset.leaveAct.toLowerCase()}`);
        await loadPendingLeaves();
      });
    }
    await loadPendingLeaves();
    const byId = Object.fromEntries(emps.map(e => [e.id, e]));
    const now = att.filter(a => a.attendance_date === today());
    const count = (list, s) => list.filter(a => a.status === s).length;
    const present = count(now, "Present"), half = count(now, "Half Day");
    $("date").textContent = new Date().toLocaleDateString("en-IN", { dateStyle: "full" });
    $("stats").innerHTML = [
      ["Total headcount", emps.length, "Employees on record"],
      ["Attendance today", now.length ? Math.round((present + half) / now.length * 100) + "%" : "-", `${present} present, ${half} half day, ${count(now, "Absent")} absent`],
      ["On leave today", count(now, "Leave") + count(now, "Vacation"), `${Math.max(0, emps.length - now.length)} not marked yet`],
      ["Departments", depts.length, "Active teams"]
    ].map(([l, v, n]) => `<div class="stat">${l}<b>${v}</b><small>${n}</small></div>`).join("");

    const days = [...Array(14)].map((_, i) => { const d = new Date(); d.setDate(d.getDate() - 13 + i); return d.toLocaleDateString("en-CA"); });
    const data = days.map(d => { const list = att.filter(a => a.attendance_date === d); return [d, count(list, "Present"), list.length]; });
    const max = Math.max(1, ...data.map(d => d[2])), y = n => 170 - n / max * 150;
    $("chart").innerHTML = `<svg viewBox="0 0 700 195" width="100%" role="img" aria-label="Daily attendance">
      <text x="0" y="18">${max}</text><text x="0" y="170">0</text>
      ${data.map(([d, p], i) => `<rect x="${35 + i * 47}" y="${y(p)}" width="20" height="${170 - y(p)}" rx="3" fill="#46A8A9"><title>${d}: ${p} present</title></rect>${i % 2 ? "" : `<text x="${30 + i * 47}" y="188">${d.slice(5)}</text>`}`).join("")}
      <polyline fill="none" stroke="#254899" stroke-width="3" points="${data.map((d, i) => `${45 + i * 47},${y(d[2])}`).join(" ")}"/></svg>`;

    $("deptBars").innerHTML = depts.map(d => { const p = emps.length ? Math.round(d.employee_count / emps.length * 100) : 0;
      return `<div class="dept"><span>${esc(d.name)}</span><div><div class="bar" style="width:${p}%"></div></div><b>${p}%</b></div>`; }).join("") || "No departments yet.";
    $("away").innerHTML = now.filter(a => a.status === "Leave" || a.status === "Absent" || a.status === "Vacation").map(a => `<div class="d-flex justify-content-between border-bottom py-2"><span>${esc(byId[a.employee_id]?.name)}</span><span>${statusPill(a.status)}</span></div>`).join("") || "Nobody is marked absent or on leave.";
    rows($("rows"), [...att].sort((a, b) => b.marked_at.localeCompare(a.marked_at)).slice(0, 6), a => [esc(byId[a.employee_id]?.name), esc(byId[a.employee_id]?.department_name), statusPill(a.status), new Date(a.marked_at).toLocaleString()]);
  },

  async employees() {
    let list = [], latest = 0;
    options($("dept"), await api("/departments"), "All departments");
    const load = run(async () => {
      const request = ++latest, q = $("q").value.trim(), dept = $("dept").value;
      let data;
      try { data = q ? await api(`/search-employee/${encodeURIComponent(q)}`) : await allEmployees(); }
      catch (e) { if (e.status !== 404) throw e; data = []; }
      if (request !== latest) return; // ignore stale search results
      list = data.filter(e => !dept || e.department_id == dept);
      rows($("rows"), list, e => [
        ...empCols(e),
        `<div class="action-icons">
          <button type="button" class="btn btn-sm btn-outline-secondary" data-act="view" data-id="${e.id}">View</button>
          ${iconLink(`/employees/${e.id}/edit`, ICON_EDIT, "Edit employee", "icon-edit")}
          ${iconButton("del", e.id, ICON_DELETE, "Delete employee", "icon-delete")}
        </div>`
      ]);
    });
    $("q").value = new URLSearchParams(location.search).get("q") || "";
    $("q").oninput = $("dept").onchange = load;
    $("rows").onclick = run(async ev => {
      const b = ev.target.closest("[data-act]");
      if (!b) return;
      const e = await api(`/employees/${b.dataset.id}`);
      if (b.dataset.act === "del") return confirmDelete(`/employees/${e.id}`, e.name, load);
      modal(e.name, ["Email", "Phone", "Department", "Designation", "Salary", "Hire date"].map((l, i) => `<p><b>${l}:</b> ${empDetailCols(e)[i]}</p>`).join(""));
    });
    await load();
  },

  async form() {
    const form = $("empForm"), id = document.body.dataset.emp;
    options(form.department_id, await api("/departments"), "Select a department");
    if (id) {
      const e = await api(`/employees/${id}`);
      for (const el of form.elements) if (el.name) el.value = e[el.name] ?? "";
    }
    form.onsubmit = run(async ev => {
      ev.preventDefault();
      const d = Object.fromEntries(new FormData(form));
      for (const k of ["name", "email", "phone", "designation"]) d[k] = d[k].trim();
      d.salary = Number(d.salary);
      d.department_id = Number(d.department_id);
      if (!d.hire_date) delete d.hire_date;
      await api(id ? `/employees/${id}` : "/employees", id ? "PUT" : "POST", d);
      toast("Employee saved");
      setTimeout(() => location.href = "/employees", 800);
    });
  },

  async departments() {
    const form = $("deptForm");
    let list = [];
    const load = async () => {
      list = await api("/departments");
      rows($("rows"), list, d => [
        esc(d.name),
        esc(d.description || "-"),
        d.employee_count,
        `<div class="action-icons">
          ${iconLink(`/departments/${d.id}/edit`, ICON_EDIT, "Edit department", "icon-edit")}
          ${iconButton("del", d.id, ICON_DELETE, "Delete department", "icon-delete")}
        </div>`
      ]);
    };
    form.onsubmit = run(async ev => {
      ev.preventDefault();
      const { name, description } = Object.fromEntries(new FormData(form));
      await api("/departments", "POST", { name: name.trim(), description: description.trim() || null });
      toast("Department added");
      form.reset();
      await load();
    });
    $("rows").onclick = ev => {
      const b = ev.target.closest("[data-act]");
      if (!b) return;
      const d = list.find(x => x.id == b.dataset.id);
      if (b.dataset.act === "del") return confirmDelete(`/departments/${d.id}`, d.name, load);
    };
    await load();
  },

  async edit_department() {
    const form = $("deptEditForm"), id = document.body.dataset.dept;
    const dept = await api(`/departments/${id}`);
    form.elements.name.value = dept.name ?? "";
    form.elements.description.value = dept.description ?? "";
    form.onsubmit = run(async ev => {
      ev.preventDefault();
      const { name, description } = Object.fromEntries(new FormData(form));
      await api(`/departments/${id}`, "PUT", { name: name.trim(), description: description.trim() || null });
      toast("Department updated");
      setTimeout(() => location.href = "/departments", 600);
    });
  },

  async attendance() {
    const form = $("attForm"), vacForm = $("vacForm"), emps = await allEmployees();
    const names = Object.fromEntries(emps.map(e => [e.id, e.name]));
    options(form.elements.employee, emps, "Select employee");
    options($("fEmp"), emps, "All employees");
    const todayStr = today();
    form.elements.date.value = todayStr;
    vacForm.elements.vacation_date.value = todayStr;

    const now = new Date();
    let viewYear = now.getFullYear(), viewMonth = now.getMonth();
    let selectedDate = "";
    let allAtt = [];
    let vacations = [];

    const loadVacations = async () => {
      try { vacations = await api("/vacations"); }
      catch { vacations = []; } // gracefully handle older API without /vacations
    };

    const renderVacations = () => {
      const listEl = $("vacList");
      if (!vacations.length) {
        listEl.innerHTML = `<p class="text-muted small mb-0">No vacation days added yet. Add a date above to highlight it in purple on the calendar.</p>`;
        return;
      }
      listEl.innerHTML = vacations.map(v => `
        <div class="vac-item">
          <div>
            <strong>${esc(v.name)}</strong>
            <small>${esc(v.vacation_date)}</small>
          </div>
          ${iconButton("del-vac", v.id, ICON_DELETE, "Remove vacation", "icon-delete")}
        </div>
      `).join("");
    };

    const renderCalendar = () => {
      const title = new Date(viewYear, viewMonth, 1).toLocaleDateString("en-IN", { month: "long", year: "numeric" });
      $("calTitle").textContent = title;
      const firstDay = new Date(viewYear, viewMonth, 1).getDay();
      const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();

      const vacMap = Object.fromEntries(vacations.map(v => [v.vacation_date, v.name]));
      const empFilter = $("fEmp").value;
      const attByDate = {};
      for (const a of allAtt) {
        if (empFilter && String(a.employee_id) !== empFilter) continue;
        (attByDate[a.attendance_date] ||= []).push(a);
      }

      const cells = [];
      for (let i = 0; i < firstDay; i++) cells.push(`<div class="cal-day is-empty" aria-hidden="true"></div>`);

      for (let day = 1; day <= daysInMonth; day++) {
        const dStr = fmtDate(viewYear, viewMonth, day);
        const dow = new Date(viewYear, viewMonth, day).getDay();
        const isWeekend = dow === 0 || dow === 6;
        const recs = attByDate[dStr] || [];
        const hasLeave = recs.some(r => r.status === "Leave" || r.status === "Vacation");
        const vacName = vacMap[dStr];
        const isVacation = Boolean(vacName) || hasLeave;

        const cls = ["cal-day"];
        if (isWeekend) cls.push("is-weekend");
        if (isVacation) cls.push("is-vacation");
        if (dStr === todayStr) cls.push("is-today");
        if (dStr === selectedDate) cls.push("is-selected");

        const tag = vacName
          ? `<span class="cal-tag" title="${esc(vacName)}">${esc(vacName)}</span>`
          : hasLeave
            ? `<span class="cal-tag">Vacation</span>`
            : isWeekend
              ? `<span class="cal-tag">Holiday</span>`
              : "";

        const dotKinds = new Set();
        recs.forEach(r => {
          if (r.status === "Present") dotKinds.add("present");
          else if (r.status === "Half Day") dotKinds.add("half");
          else if (r.status === "Absent") dotKinds.add("absent");
          else if (r.status === "Leave" || r.status === "Vacation") dotKinds.add("vacation");
        });
        const dots = dotKinds.size ? `<div class="cal-dots">${[...dotKinds].map(k => `<i class="dot dot-${k}"></i>`).join("")}</div>` : "";

        const tooltipParts = [dStr];
        if (isWeekend) tooltipParts.push("Holiday (Weekend)");
        if (vacName) tooltipParts.push(`Vacation: ${vacName}`);
        if (recs.length) tooltipParts.push(`${recs.length} record(s)`);

        cells.push(`<button type="button" class="${cls.join(" ")}" data-date="${dStr}" title="${esc(tooltipParts.join(" · "))}">
          <span class="cal-num">${day}</span>
          ${tag}
          ${dots}
        </button>`);
      }
      $("calGrid").innerHTML = cells.join("");
    };

    const loadTable = run(async () => {
      const p = new URLSearchParams();
      if ($("fEmp").value) p.set("employee_id", $("fEmp").value);
      if ($("fDate").value) p.set("attendance_date", $("fDate").value);
      rows($("rows"), await api(`/attendance?${p}`), a => [
        a.attendance_date,
        esc(names[a.employee_id] || a.employee_id),
        statusPill(a.status),
        new Date(a.marked_at).toLocaleString()
      ]);
    });

    const refreshAll = run(async () => {
      const [attData] = await Promise.all([api("/attendance"), loadVacations()]);
      allAtt = attData;
      renderVacations();
      renderCalendar();
      await loadTable();
    });

    $("calPrev").onclick = () => {
      viewMonth--;
      if (viewMonth < 0) { viewMonth = 11; viewYear--; }
      renderCalendar();
    };
    $("calNext").onclick = () => {
      viewMonth++;
      if (viewMonth > 11) { viewMonth = 0; viewYear++; }
      renderCalendar();
    };
    $("calToday").onclick = () => {
      const t = new Date();
      viewYear = t.getFullYear();
      viewMonth = t.getMonth();
      selectedDate = todayStr;
      $("fDate").value = todayStr;
      form.elements.date.value = todayStr;
      vacForm.elements.vacation_date.value = todayStr;
      renderCalendar();
      loadTable();
    };
    $("calGrid").onclick = ev => {
      const btn = ev.target.closest("[data-date]");
      if (!btn) return;
      selectedDate = btn.dataset.date;
      form.elements.date.value = selectedDate;
      vacForm.elements.vacation_date.value = selectedDate;
      $("fDate").value = selectedDate;
      renderCalendar();
      loadTable();
    };
    $("clearDate").onclick = () => {
      selectedDate = "";
      $("fDate").value = "";
      renderCalendar();
      loadTable();
    };

    vacForm.onsubmit = run(async ev => {
      ev.preventDefault();
      const { vacation_date, name } = Object.fromEntries(new FormData(vacForm));
      await api("/vacations", "POST", { vacation_date, name: name.trim() });
      toast("Vacation day added");
      const [y, m] = vacation_date.split("-").map(Number);
      viewYear = y; viewMonth = m - 1;
      vacForm.elements.name.value = "";
      await refreshAll();
    });

    $("vacList").onclick = ev => {
      const b = ev.target.closest("[data-act='del-vac']");
      if (!b) return;
      const v = vacations.find(x => x.id == b.dataset.id);
      if (v) confirmDelete(`/vacations/${v.id}`, v.name, refreshAll);
    };

    form.onsubmit = run(async ev => {
      ev.preventDefault();
      const f = form.elements;
      await api(`/attendance/${f.employee.value}`, "POST", { attendance_date: f.date.value, status: f.status.value });
      toast("Attendance marked");
      await refreshAll();
    });

    $("fEmp").onchange = () => { renderCalendar(); loadTable(); };
    $("fDate").onchange = () => {
      selectedDate = $("fDate").value;
      if (selectedDate) {
        const [y, m] = selectedDate.split("-").map(Number);
        viewYear = y; viewMonth = m - 1;
      }
      renderCalendar();
      loadTable();
    };

    await refreshAll();
  },

  async leave_requests() {
    const filterEl = $("leaveStatusFilter");
    const load = run(async () => {
      const st = filterEl.value;
      const list = await api(`/leaves${st ? `?status=${encodeURIComponent(st)}` : ""}`);
      rows($("adminLeaveRows"), list, l => [
        esc(l.employee_name),
        esc(l.department_name),
        esc(l.leave_type),
        `<span class="text-nowrap">${l.start_date} &rarr; ${l.end_date}</span>`,
        l.days,
        esc(l.reason),
        statusPill(l.status),
        l.status === "Pending"
          ? `<div class="d-flex gap-1">
               <button type="button" class="btn btn-sm btn-outline-success" data-leave-act="Approved" data-id="${l.id}">Approve</button>
               <button type="button" class="btn btn-sm btn-outline-danger" data-leave-act="Rejected" data-id="${l.id}">Reject</button>
             </div>`
          : `<span class="text-muted small">Processed</span>`,
      ]);
    });
    filterEl.onchange = load;
    $("refreshLeaves").onclick = load;
    $("adminLeaveRows").onclick = run(async ev => {
      const b = ev.target.closest("[data-leave-act]");
      if (!b) return;
      await api(`/leaves/${b.dataset.id}`, "PATCH", { status: b.dataset.leaveAct });
      toast(`Leave request ${b.dataset.leaveAct.toLowerCase()}`);
      await load();
    });
    await load();
  },

  async user_dashboard() {
    const empId = await resolvePortalEmpId();
    $("pDate").textContent = new Date().toLocaleDateString("en-IN", { dateStyle: "full" });
    const btn = $("checkBtn");
    let state = null;

    const load = async () => {
      state = await api(`/portal/employees/${empId}/dashboard`);
      const ta = state.today_attendance;
      const checkedIn = Boolean(ta && ta.check_in_at);
      const checkedOut = Boolean(ta && ta.check_out_at);

      if (!checkedIn) {
        btn.disabled = false;
        btn.className = "btn btn-primary";
        btn.textContent = "Check In";
        $("checkStatus").textContent = "Not checked in yet";
      } else if (!checkedOut) {
        btn.disabled = false;
        btn.className = "btn btn-danger";
        btn.textContent = "Check Out";
        $("checkStatus").textContent = `Checked in at ${fmtTime(ta.check_in_at)}`;
      } else {
        btn.disabled = true;
        btn.className = "btn btn-secondary";
        btn.textContent = "Completed";
        $("checkStatus").textContent = `Completed (${ta.total_hours ?? 0} hrs)`;
      }

      const hol = state.upcoming_holiday;
      const holDate = new Date(hol.date + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short" });
      $("pStats").innerHTML = [
        ["Remaining Leaves", state.remaining_leaves, `${state.used_leaves} of ${state.annual_leave_quota} used this year`],
        ["Current Month Attendance", `${state.month_attendance.percentage}%`, `${state.month_attendance.present_days} present / ${state.month_attendance.total_marked} marked (${state.month_attendance.month_label})`],
        ["Upcoming Holiday", holDate, `${esc(hol.name)}`]
      ].map(([l, v, n]) => `<div class="stat">${l}<b>${v}</b><small>${n}</small></div>`).join("");

      $("todaySummary").innerHTML = ta
        ? `<div class="d-flex justify-content-between py-1"><span>Status</span><span>${statusPill(ta.status)}</span></div>
           <div class="d-flex justify-content-between py-1"><span>Check-In</span><b>${fmtTime(ta.check_in_at)}</b></div>
           <div class="d-flex justify-content-between py-1"><span>Check-Out</span><b>${fmtTime(ta.check_out_at)}</b></div>
           <div class="d-flex justify-content-between py-1"><span>Total Hours</span><b>${ta.total_hours != null ? ta.total_hours + " hrs" : "-"}</b></div>`
        : "No attendance recorded for today yet. Click <b>Check In</b> to start your day.";

      $("announcements").innerHTML = state.announcements.length
        ? state.announcements.map(a => `<article class="ann-item">
            <h3>${esc(a.title)}</h3>
            <p>${esc(a.body)}</p>
            <small>Posted ${new Date(a.posted_at).toLocaleDateString("en-IN", { dateStyle: "medium" })}</small>
          </article>`).join("")
        : `<p class="text-muted mb-0">No announcements at the moment.</p>`;
    };

    btn.onclick = run(async () => {
      const checkedIn = Boolean(state?.today_attendance?.check_in_at);
      await api(`/portal/employees/${empId}/${checkedIn ? "check-out" : "check-in"}`, "POST");
      toast(checkedIn ? "Checked out successfully" : "Checked in successfully");
      await load();
    });

    await load();
  },

  async profile() {
    const empId = await resolvePortalEmpId();
    const form = $("profileForm");
    const render = emp => {
      $("pfId").textContent = `#${emp.id}`;
      $("pfName").textContent = emp.name;
      $("pfDept").textContent = emp.department_name;
      $("pfRole").textContent = emp.designation;
      $("pfJoin").textContent = emp.hire_date;
      $("pfEmail").textContent = emp.email;
      form.elements.phone.value = emp.phone ?? "";
      form.elements.address.value = emp.address ?? "";
      form.elements.emergency_contact.value = emp.emergency_contact ?? "";
    };
    render(await api(`/portal/employees/${empId}/profile`));
    form.onsubmit = run(async ev => {
      ev.preventDefault();
      const payload = {
        phone: form.elements.phone.value.trim() || null,
        address: form.elements.address.value.trim() || null,
        emergency_contact: form.elements.emergency_contact.value.trim() || null,
      };
      const updated = await api(`/portal/employees/${empId}/profile`, "PATCH", payload);
      render(updated);
      toast("Personal details updated");
    });
  },

  async attendance_leaves() {
    const empId = await resolvePortalEmpId();
    const form = $("leaveForm");
    const todayStr = today();
    form.elements.start_date.value = todayStr;
    form.elements.end_date.value = todayStr;
    $("attMonth").value = todayStr.slice(0, 7);

    const now = new Date();
    let viewYear = now.getFullYear(), viewMonth = now.getMonth();
    let selectedDate = "";
    let myLeaves = [];
    let myAtt = [];
    let vacations = [];

    const loadVacations = async () => {
      try { vacations = await api("/vacations"); }
      catch { vacations = []; }
    };

    const renderUserCalendar = () => {
      $("uCalTitle").textContent = new Date(viewYear, viewMonth, 1).toLocaleDateString("en-IN", { month: "long", year: "numeric" });
      const firstDay = new Date(viewYear, viewMonth, 1).getDay();
      const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();

      const vacMap = Object.fromEntries(vacations.map(v => [v.vacation_date, v.name]));
      const attMap = Object.fromEntries(myAtt.map(a => [a.attendance_date, a]));
      const leaveByDate = {};
      for (const l of myLeaves) {
        if (l.status === "Rejected") continue;
        let cur = new Date(l.start_date + "T00:00:00");
        const end = new Date(l.end_date + "T00:00:00");
        while (cur <= end) {
          const k = fmtDate(cur.getFullYear(), cur.getMonth(), cur.getDate());
          if (!leaveByDate[k] || l.status === "Approved") leaveByDate[k] = l;
          cur.setDate(cur.getDate() + 1);
        }
      }

      const cells = [];
      for (let i = 0; i < firstDay; i++) cells.push(`<div class="cal-day is-empty" aria-hidden="true"></div>`);

      for (let day = 1; day <= daysInMonth; day++) {
        const dStr = fmtDate(viewYear, viewMonth, day);
        const dow = new Date(viewYear, viewMonth, day).getDay();
        const isWeekend = dow === 0 || dow === 6;
        const vacName = vacMap[dStr];
        const lv = leaveByDate[dStr];
        const att = attMap[dStr];

        const cls = ["cal-day"];
        if (isWeekend) cls.push("is-weekend");
        if (vacName || (lv && lv.status === "Approved") || (att && (att.status === "Leave" || att.status === "Vacation"))) {
          cls.push("is-vacation");
        } else if (lv && lv.status === "Pending") {
          cls.push("is-pending");
        }
        if (dStr === todayStr) cls.push("is-today");
        if (dStr === selectedDate) cls.push("is-selected");

        let tag = "";
        if (vacName) tag = `<span class="cal-tag" title="${esc(vacName)}">${esc(vacName)}</span>`;
        else if (lv && lv.status === "Approved") tag = `<span class="cal-tag">Approved</span>`;
        else if (lv && lv.status === "Pending") tag = `<span class="cal-tag">Pending</span>`;
        else if (att && (att.status === "Leave" || att.status === "Vacation")) tag = `<span class="cal-tag">${esc(att.status)}</span>`;
        else if (isWeekend) tag = `<span class="cal-tag">Weekend</span>`;

        const dots = [];
        if (att?.status === "Present") dots.push("present");
        else if (att?.status === "Half Day") dots.push("half");
        else if (att?.status === "Absent") dots.push("absent");
        const dotHtml = dots.length ? `<div class="cal-dots">${dots.map(k => `<i class="dot dot-${k}"></i>`).join("")}</div>` : "";

        const tip = [dStr];
        if (isWeekend) tip.push("Weekend Holiday");
        if (vacName) tip.push(`Vacation: ${vacName}`);
        if (lv) tip.push(`${lv.leave_type} (${lv.status})`);
        if (att) tip.push(`Attendance: ${att.status}`);

        cells.push(`<button type="button" class="${cls.join(" ")}" data-date="${dStr}" title="${esc(tip.join(" · "))}">
          <span class="cal-num">${day}</span>
          ${tag}
          ${dotHtml}
        </button>`);
      }
      $("uCalGrid").innerHTML = cells.join("");
    };

    const loadLeaves = async () => {
      myLeaves = await api(`/portal/employees/${empId}/leaves`);
      rows($("leaveRows"), myLeaves, l => [
        esc(l.leave_type),
        l.start_date,
        l.end_date,
        l.days,
        esc(l.reason),
        statusPill(l.status),
      ]);
    };

    const loadAtt = async () => {
      const m = $("attMonth").value;
      myAtt = await api(`/portal/employees/${empId}/attendance${m ? `?month=${m}` : ""}`);
      rows($("attLogRows"), myAtt, a => [
        a.attendance_date,
        fmtTime(a.check_in_at),
        fmtTime(a.check_out_at),
        a.total_hours != null ? `${a.total_hours} hrs` : "-",
        statusPill(a.status),
      ]);
    };

    const syncMonthAndRefresh = async () => {
      $("attMonth").value = `${viewYear}-${String(viewMonth + 1).padStart(2, "0")}`;
      await loadAtt();
      renderUserCalendar();
    };

    $("uCalPrev").onclick = run(async () => {
      viewMonth--;
      if (viewMonth < 0) { viewMonth = 11; viewYear--; }
      await syncMonthAndRefresh();
    });
    $("uCalNext").onclick = run(async () => {
      viewMonth++;
      if (viewMonth > 11) { viewMonth = 0; viewYear++; }
      await syncMonthAndRefresh();
    });
    $("uCalToday").onclick = run(async () => {
      const t = new Date();
      viewYear = t.getFullYear();
      viewMonth = t.getMonth();
      selectedDate = todayStr;
      form.elements.start_date.value = todayStr;
      form.elements.end_date.value = todayStr;
      await syncMonthAndRefresh();
    });
    $("uCalGrid").onclick = ev => {
      const btn = ev.target.closest("[data-date]");
      if (!btn) return;
      selectedDate = btn.dataset.date;
      form.elements.start_date.value = selectedDate;
      form.elements.end_date.value = selectedDate;
      renderUserCalendar();
    };

    form.onsubmit = run(async ev => {
      ev.preventDefault();
      const d = Object.fromEntries(new FormData(form));
      if (d.end_date < d.start_date) {
        toast("End date cannot be earlier than start date.", "danger");
        return;
      }
      await api(`/portal/employees/${empId}/leaves`, "POST", {
        leave_type: d.leave_type,
        start_date: d.start_date,
        end_date: d.end_date,
        reason: d.reason.trim(),
      });
      toast("Leave request submitted");
      form.reset();
      form.elements.start_date.value = todayStr;
      form.elements.end_date.value = todayStr;
      await loadLeaves();
      renderUserCalendar();
    });

    $("attMonth").onchange = run(async () => {
      const val = $("attMonth").value;
      if (val) {
        const [y, m] = val.split("-").map(Number);
        viewYear = y;
        viewMonth = m - 1;
      }
      await loadAtt();
      renderUserCalendar();
    });

    await Promise.all([loadLeaves(), loadAtt(), loadVacations()]);
    renderUserCalendar();
  },

  async payroll() {
    const empId = await resolvePortalEmpId();
    const [emp, slips] = await Promise.all([
      api(`/portal/employees/${empId}/profile`),
      api(`/portal/employees/${empId}/payroll`),
    ]);
    rows($("payrollRows"), slips, s => [
      esc(monthName(s.month, s.year)),
      money(s.basic_pay),
      money(s.allowances),
      money(s.deductions),
      `<b>${money(s.net_pay)}</b>`,
      `<button type="button" class="btn btn-sm btn-outline-primary" data-slip="${s.id}">View Payslip</button>`,
    ]);

    const psModal = bootstrap.Modal.getOrCreateInstance($("payslipModal"));
    $("payrollRows").onclick = ev => {
      const b = ev.target.closest("[data-slip]");
      if (!b) return;
      const s = slips.find(x => String(x.id) === b.dataset.slip);
      if (!s) return;
      const label = monthName(s.month, s.year);
      $("psTitle").textContent = `Payslip — ${label}`;
      $("psBody").innerHTML = `
        <div class="d-flex flex-wrap justify-content-between gap-2 pb-2 border-bottom small">
          <div><b>${esc(emp.name)}</b> (ID #${emp.id})<br>${esc(emp.designation)} &middot; ${esc(emp.department_name)}</div>
          <div class="text-end">Work Email: ${esc(emp.email)}<br>Pay Period: ${esc(label)}</div>
        </div>
        <div class="payslip-grid">
          <div class="payslip-box">
            <h3>Earnings</h3>
            <div class="payslip-row"><span>Basic Pay</span><b>${money(s.basic_pay)}</b></div>
            <div class="payslip-row"><span>Allowances</span><b>${money(s.allowances)}</b></div>
            <div class="payslip-row"><span>Gross Pay</span><b>${money(s.basic_pay + s.allowances)}</b></div>
          </div>
          <div class="payslip-box">
            <h3>Deductions</h3>
            <div class="payslip-row"><span>PF / Tax Deductions</span><b>${money(s.deductions)}</b></div>
            <div class="payslip-row"><span>Total Deductions</span><b>${money(s.deductions)}</b></div>
          </div>
        </div>
        <div class="payslip-net"><span>Net Pay</span><span>${money(s.net_pay)}</span></div>
      `;
      psModal.show();
    };

    $("psPrint").onclick = () => {
      document.body.classList.add("printing-payslip");
      window.print();
      document.body.classList.remove("printing-payslip");
    };
  },

  async directory() {
    options($("dirDept"), await api("/departments"), "All departments");
    $("dirQ").value = new URLSearchParams(location.search).get("q") || "";
    let latest = 0;
    const load = run(async () => {
      const req = ++latest;
      const p = new URLSearchParams();
      if ($("dirQ").value.trim()) p.set("q", $("dirQ").value.trim());
      if ($("dirDept").value) p.set("department_id", $("dirDept").value);
      const list = await api(`/portal/directory?${p}`);
      if (req !== latest) return;
      rows($("dirRows"), list, e => [
        esc(e.name),
        esc(e.department_name),
        esc(e.designation),
        `<a href="mailto:${esc(e.email)}">${esc(e.email)}</a>`,
      ]);
    });
    $("dirQ").oninput = $("dirDept").onchange = load;
    await load();
  }
};
run(pages[document.body.dataset.page])();
