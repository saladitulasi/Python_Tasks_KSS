# Employee Management System

FastAPI (data, port 8000) + Flask (pages, port 5000) + MySQL.

```
ems/
  main.py  config.py  app.py  requirements.txt
  templates/  base, dashboard, employees, add_employee, edit_employee,
              _employee_form, departments, attendance, reports (.html)
  static/css/style.css   static/js/script.js
```

## 1. MySQL
Start the MySQL server, then in MySQL Workbench or the `mysql` client run:

    CREATE DATABASE employee_db CHARACTER SET utf8mb4;

Tables are created automatically when FastAPI starts.

## 2. Install (VS Code: File > Open Folder > ems, then Terminal > New Terminal)
Windows PowerShell:

    python -m venv venv
    .\venv\Scripts\python -m pip install -r requirements.txt

macOS / Linux:

    python3 -m venv venv
    venv/bin/python -m pip install -r requirements.txt

## 3. Run (two terminals, both inside ems)
Terminal 1 (Windows):

    $env:DB_PASSWORD="your_mysql_password"
    .\venv\Scripts\python -m uvicorn main:app --reload

Terminal 2 (Windows):

    .\venv\Scripts\python app.py

macOS / Linux:

    DB_PASSWORD='your_mysql_password' venv/bin/python -m uvicorn main:app --reload
    venv/bin/python app.py

You can instead replace `change_me` in config.py.

## 4. Use
Open http://127.0.0.1:5000 (API docs: http://127.0.0.1:8000/docs).
Add a department first, then employees, then mark attendance.

## Troubleshooting
- Access denied: wrong MySQL user or password.
- Unknown database: run the CREATE DATABASE command.
- "Cannot reach the API": keep terminal 1 running.
- Bootstrap and the font load from a CDN, so the pages need internet access.

The app has no login, so run it only on your own computer.
