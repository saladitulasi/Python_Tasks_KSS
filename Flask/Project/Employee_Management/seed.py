"""Load 15 SAMPLE employees.  python seed.py [--attendance]
--attendance also adds 14 days of made-up attendance so the chart has data."""
import random
import sys
from datetime import date, datetime, time, timedelta

from main import Attendance, Department, Employee, SessionLocal

PEOPLE = {  # department: (name, designation, monthly salary)
    "Engineering": [("Aarav Sharma", "Software Engineer", 72000), ("Priya Reddy", "Senior Developer", 105000),
                    ("Rohan Mehta", "QA Engineer", 58000), ("Sneha Iyer", "DevOps Engineer", 88000),
                    ("Karthik Rao", "Tech Lead", 135000)],
    "Sales": [("Ananya Gupta", "Sales Executive", 45000), ("Vikram Singh", "Sales Manager", 92000),
              ("Meera Nair", "Account Executive", 52000), ("Arjun Verma", "Business Developer", 60000)],
    "Operations": [("Kavya Menon", "Operations Analyst", 55000), ("Rahul Das", "Operations Manager", 98000),
                   ("Divya Joshi", "Coordinator", 42000)],
    "HR": [("Neha Kapoor", "HR Manager", 85000), ("Sanjay Kumar", "Recruiter", 48000),
           ("Pooja Shetty", "HR Executive", 40000)],
}

with SessionLocal() as db:
    added, number = [], 0
    for dept_name, people in PEOPLE.items():
        dept = db.query(Department).filter_by(name=dept_name).first() or Department(name=dept_name)
        db.add(dept)
        for name, role, salary in people:
            number += 1
            email = name.lower().replace(" ", ".") + "@example.com"
            employee = db.query(Employee).filter_by(email=email).first()
            if not employee:
                employee = Employee(name=name, email=email, phone=f"90000000{number:02d}",
                                    department=dept, designation=role, salary=salary,
                                    hire_date=date(2024, 1, 15) + timedelta(days=number * 45))
                db.add(employee)
            added.append(employee)
    db.flush()
    if "--attendance" in sys.argv:
        for offset in range(14):
            day = date.today() - timedelta(days=offset)
            for e in added:
                if not db.query(Attendance).filter_by(employee_id=e.id, attendance_date=day).first():
                    status = random.choices(["Present", "Absent", "Leave", "Half Day"], [85, 5, 5, 5])[0]
                    db.add(Attendance(employee_id=e.id, attendance_date=day, status=status,
                                      marked_at=datetime.combine(day, time(9, random.randrange(60)))))
    db.commit()
    print("Sample data loaded: 15 employees.")
