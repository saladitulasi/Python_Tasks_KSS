"""Flask serves the pages only. All data goes through the FastAPI app."""
import hmac
import json
from urllib.parse import urlencode
from urllib.request import urlopen

from flask import Flask, redirect, render_template, request, session, url_for
from config import (
    API_URL, ADMIN_USER, ADMIN_PASSWORD, USER_LOGIN, USER_PASSWORD, SECRET_KEY,
)

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

ADMIN_ONLY_ENDPOINTS = {
    "dashboard", "employees", "add_employee", "edit_employee",
    "departments", "edit_department", "attendance", "leave_requests",
}


def same(a, b):
    return hmac.compare_digest(a.encode(), b.encode())


def resolve_employee_id(identifier):
    """Best-effort lookup of the logged-in user's employee_id from FastAPI."""
    try:
        url = f"{API_URL}/portal/resolve?{urlencode({'identifier': identifier})}"
        with urlopen(url, timeout=2) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("id")
    except Exception:
        return None


@app.before_request
def require_login():
    if request.endpoint in ("login", "static"):
        return None
    if not session.get("user"):
        return redirect(url_for("login"))
    if session.get("role") == "user" and request.endpoint in ADMIN_ONLY_ENDPOINTS:
        return redirect(url_for("user_dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    role = "admin"
    if request.method == "POST":
        role = request.form.get("role", "admin").strip().lower()
        if role not in ("admin", "user"):
            role = "admin"
        user = request.form.get("user_id", "").strip()
        password = request.form.get("password", "")
        if role == "admin":
            if not ADMIN_PASSWORD:
                error = "No admin password is set. Set EMS_PASSWORD and restart app.py."
            elif same(user, ADMIN_USER) and same(password, ADMIN_PASSWORD):
                session.clear()
                session["user"] = user
                session["role"] = "admin"
                return redirect(url_for("dashboard"))
            else:
                error = "Incorrect admin ID or password."
        else:
            if not USER_PASSWORD:
                error = "No user password is set. Set EMS_MEMBER_PASSWORD and restart app.py."
            elif same(user, USER_LOGIN) and same(password, USER_PASSWORD):
                session.clear()
                session["user"] = user
                session["role"] = "user"
                emp_id = resolve_employee_id(user)
                if emp_id is not None:
                    session["employee_id"] = emp_id
                return redirect(url_for("user_dashboard"))
            else:
                error = "Incorrect user ID or password."
    return render_template("login.html", error=error, role=role)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.context_processor
def inject_api():
    return {"api_url": API_URL}


def page(template):
    return lambda **kwargs: render_template(template, **kwargs)


for url, name in [("/", "dashboard"), ("/employees", "employees"),
                  ("/employees/add", "add_employee"), ("/departments", "departments"),
                  ("/attendance", "attendance"), ("/leave-requests", "leave_requests"),
                  ("/dashboard", "user_dashboard"), ("/profile", "profile"),
                  ("/attendance-leaves", "attendance_leaves"),
                  ("/payroll", "payroll"), ("/directory", "directory")]:
    app.add_url_rule(url, name, page(f"{name}.html"))
app.add_url_rule("/employees/<int:emp_id>/edit", "edit_employee", page("edit_employee.html"))
app.add_url_rule("/departments/<int:dept_id>/edit", "edit_department", page("edit_department.html"))

if __name__ == "__main__":
    app.run(port=5000, debug=True)
