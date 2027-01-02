# ============================================================
# EMPLOYEE MANAGEMENT SYSTEM  (FastAPI + SQLAlchemy + MySQL)
# Run:  uvicorn main:app --reload
# Docs: http://127.0.0.1:8000/docs
# ============================================================

from datetime import date, datetime, timedelta
from typing import List, Optional

from fastapi.middleware.cors import CORSMiddleware
from fastapi import Depends, FastAPI, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import (
    Date, Float, ForeignKey, Integer, String, UniqueConstraint,
    create_engine, func, inspect, text,
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker,
)

from config import (
    ANNUAL_LEAVE_QUOTA, DATABASE_URL, FRONTEND_ORIGINS, USER_EMPLOYEE_ID,
)

# ------------------------------------------------------------
# 1. DATABASE SETUP
# ------------------------------------------------------------
# Connection settings live in config.py
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ------------------------------------------------------------
# 2. DATABASE MODELS
# ------------------------------------------------------------
class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    employees: Mapped[List["Employee"]] = relationship(back_populates="department")

    @property
    def employee_count(self) -> int:
        return len(self.employees)


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), index=True)
    designation: Mapped[str] = mapped_column(String(80))
    salary: Mapped[float] = mapped_column(Float)
    hire_date: Mapped[date] = mapped_column(Date, default=date.today)
    address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    emergency_contact: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    department: Mapped[Department] = relationship(back_populates="employees")
    attendance: Mapped[List["Attendance"]] = relationship(
        back_populates="employee", cascade="all, delete-orphan"
    )
    leave_requests: Mapped[List["LeaveRequest"]] = relationship(
        back_populates="employee", cascade="all, delete-orphan"
    )
    payrolls: Mapped[List["Payroll"]] = relationship(
        back_populates="employee", cascade="all, delete-orphan"
    )

    @property
    def department_name(self) -> str:
        return self.department.name


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (UniqueConstraint("employee_id", "attendance_date"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    attendance_date: Mapped[date] = mapped_column(Date, default=date.today)
    status: Mapped[str] = mapped_column(String(20), default="Present")
    marked_at: Mapped[datetime] = mapped_column(default=datetime.now)
    check_in_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    check_out_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    total_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    employee: Mapped[Employee] = relationship(back_populates="attendance")


class Vacation(Base):
    __tablename__ = "vacations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    vacation_date: Mapped[date] = mapped_column(Date, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))


class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    leave_type: Mapped[str] = mapped_column(String(40))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    reason: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default="Pending")
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)

    employee: Mapped[Employee] = relationship(back_populates="leave_requests")

    @property
    def days(self) -> int:
        return (self.end_date - self.start_date).days + 1


class Payroll(Base):
    __tablename__ = "payroll"
    __table_args__ = (UniqueConstraint("employee_id", "year", "month"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    month: Mapped[int] = mapped_column(Integer)
    year: Mapped[int] = mapped_column(Integer)
    basic_pay: Mapped[float] = mapped_column(Float)
    allowances: Mapped[float] = mapped_column(Float)
    deductions: Mapped[float] = mapped_column(Float)
    net_pay: Mapped[float] = mapped_column(Float)
    generated_at: Mapped[datetime] = mapped_column(default=datetime.now)

    employee: Mapped[Employee] = relationship(back_populates="payrolls")


class Announcement(Base):
    __tablename__ = "announcements"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(String(600))
    posted_at: Mapped[datetime] = mapped_column(default=datetime.now)


Base.metadata.create_all(bind=engine)


def ensure_portal_columns():
    """Safely add new User Portal columns to existing MySQL/SQLite tables."""
    inspector = inspect(engine)
    dt_type = "DATETIME"
    additions = {
        "employees": {
            "address": "VARCHAR(255) NULL",
            "emergency_contact": "VARCHAR(100) NULL",
        },
        "attendance": {
            "check_in_at": f"{dt_type} NULL",
            "check_out_at": f"{dt_type} NULL",
            "total_hours": "FLOAT NULL",
        },
    }
    with engine.begin() as conn:
        for table, cols in additions.items():
            if not inspector.has_table(table):
                continue
            existing = {c["name"] for c in inspector.get_columns(table)}
            for col_name, col_def in cols.items():
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))


def seed_default_announcements():
    """Seed sample company announcements once if the table is empty."""
    with SessionLocal() as db:
        if db.query(Announcement).first():
            return
        defaults = [
            Announcement(
                title="Annual Leave Policy Update",
                body=f"Full-time employees are eligible for {ANNUAL_LEAVE_QUOTA} paid leaves per calendar year. Please submit leave requests at least 3 days in advance.",
                posted_at=datetime.now() - timedelta(days=5),
            ),
            Announcement(
                title="Weekend Office Hours",
                body="Saturdays and Sundays remain weekly holidays. Emergency IT support is available on call for critical incidents.",
                posted_at=datetime.now() - timedelta(days=2),
            ),
            Announcement(
                title="Monthly Payroll Schedule",
                body="Monthly payslips are published on the last working day of each month under the Payroll section of the Employee Portal.",
                posted_at=datetime.now() - timedelta(hours=6),
            ),
        ]
        db.add_all(defaults)
        db.commit()


ensure_portal_columns()
seed_default_announcements()

# ------------------------------------------------------------
# 3. SCHEMAS (request / response validation)
# ------------------------------------------------------------
ATTENDANCE_STATUSES = "^(Present|Absent|Leave|Half Day|Vacation)$"
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


# ---- Department ----
class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=255)


class DepartmentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=255)


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    employee_count: int


# ---- Employee ----
class EmployeeCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(pattern=EMAIL_PATTERN)
    phone: Optional[str] = Field(default=None, max_length=20)
    department_id: int = Field(gt=0)
    designation: str = Field(min_length=2, max_length=80)
    salary: float = Field(gt=0)
    hire_date: Optional[date] = None


class EmployeeUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    email: Optional[str] = Field(default=None, pattern=EMAIL_PATTERN)
    phone: Optional[str] = Field(default=None, max_length=20)
    department_id: Optional[int] = Field(default=None, gt=0)
    designation: Optional[str] = Field(default=None, min_length=2, max_length=80)
    salary: Optional[float] = Field(default=None, gt=0)
    hire_date: Optional[date] = None


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: Optional[str] = None
    department_id: int
    department_name: str
    designation: str
    salary: float
    hire_date: date
    address: Optional[str] = None
    emergency_contact: Optional[str] = None


# ---- Attendance ----
class AttendanceCreate(BaseModel):
    attendance_date: date = Field(default_factory=date.today)
    status: str = Field(default="Present", pattern=ATTENDANCE_STATUSES)


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    attendance_date: date
    status: str
    marked_at: datetime
    check_in_at: Optional[datetime] = None
    check_out_at: Optional[datetime] = None
    total_hours: Optional[float] = None


# ---- Vacation ----
class VacationCreate(BaseModel):
    vacation_date: date
    name: str = Field(min_length=2, max_length=100)


class VacationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vacation_date: date
    name: str


# ---- User Portal Schemas ----
LEAVE_TYPES = "^(Casual Leave|Sick Leave|Earned Leave|Unpaid Leave)$"


class PortalEmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: Optional[str] = None
    address: Optional[str] = None
    emergency_contact: Optional[str] = None
    department_id: int
    department_name: str
    designation: str
    hire_date: date


class PortalProfileUpdate(BaseModel):
    phone: Optional[str] = Field(default=None, max_length=20)
    address: Optional[str] = Field(default=None, max_length=255)
    emergency_contact: Optional[str] = Field(default=None, max_length=100)


class LeaveRequestCreate(BaseModel):
    leave_type: str = Field(pattern=LEAVE_TYPES)
    start_date: date
    end_date: date
    reason: str = Field(min_length=3, max_length=500)


class LeaveRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    leave_type: str
    start_date: date
    end_date: date
    days: int
    reason: str
    status: str
    created_at: datetime


class AdminLeaveRequestOut(BaseModel):
    id: int
    employee_id: int
    employee_name: str
    department_name: str
    leave_type: str
    start_date: date
    end_date: date
    days: int
    reason: str
    status: str
    created_at: datetime


class LeaveStatusUpdate(BaseModel):
    status: str = Field(pattern="^(Approved|Rejected)$")


class PayrollOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    month: int
    year: int
    basic_pay: float
    allowances: float
    deductions: float
    net_pay: float
    generated_at: datetime


class AnnouncementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    body: str
    posted_at: datetime


class DirectoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    department_name: str
    designation: str
    email: str


# ------------------------------------------------------------
# 4. APP + HELPERS
# ------------------------------------------------------------
app = FastAPI(title="Employee Management System", version="1.1.0")
# Lets the Flask pages (port 5000) call this API from the browser
app.add_middleware(CORSMiddleware, allow_origins=FRONTEND_ORIGINS,
                   allow_methods=["*"], allow_headers=["*"])


def get_employee_or_404(db: Session, employee_id: int) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")
    return employee


def get_department_or_404(db: Session, department_id: int) -> Department:
    department = db.get(Department, department_id)
    if department is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Department not found")
    return department


def ensure_email_free(db: Session, email: str, exclude_id: Optional[int] = None):
    query = db.query(Employee).filter(func.lower(Employee.email) == email.lower())
    if exclude_id is not None:
        query = query.filter(Employee.id != exclude_id)
    if query.first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already exists")


def ensure_department_name_free(db: Session, name: str, exclude_id: Optional[int] = None):
    query = db.query(Department).filter(func.lower(Department.name) == name.lower())
    if exclude_id is not None:
        query = query.filter(Department.id != exclude_id)
    if query.first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Department already exists")


@app.get("/", tags=["Root"])
def root():
    return {"message": "Employee Management System API is running. See /docs"}


# ------------------------------------------------------------
# 5. DEPARTMENT CRUD
# ------------------------------------------------------------
@app.post("/departments", response_model=DepartmentOut,
          status_code=status.HTTP_201_CREATED, tags=["Departments"])
def add_department(payload: DepartmentCreate, db: Session = Depends(get_db)):
    ensure_department_name_free(db, payload.name)
    department = Department(**payload.model_dump())
    db.add(department)
    db.commit()
    db.refresh(department)
    return department


@app.get("/departments", response_model=List[DepartmentOut], tags=["Departments"])
def get_all_departments(db: Session = Depends(get_db)):
    return db.query(Department).order_by(Department.name).all()


@app.get("/departments/{id}", response_model=DepartmentOut, tags=["Departments"])
def get_department_by_id(id: int, db: Session = Depends(get_db)):
    return get_department_or_404(db, id)


@app.get("/departments/{id}/employees", response_model=List[EmployeeOut],
         tags=["Departments"])
def get_department_employees(id: int, db: Session = Depends(get_db)):
    department = get_department_or_404(db, id)
    return sorted(department.employees, key=lambda e: e.id)


@app.put("/departments/{id}", response_model=DepartmentOut, tags=["Departments"])
def update_department(id: int, payload: DepartmentUpdate, db: Session = Depends(get_db)):
    department = get_department_or_404(db, id)
    changes = payload.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No fields provided to update")
    if changes.get("name"):
        ensure_department_name_free(db, changes["name"], exclude_id=id)

    for field, value in changes.items():
        if field == "name" and value is None:
            continue  # name cannot be cleared
        setattr(department, field, value)

    db.commit()
    db.refresh(department)
    return department


@app.delete("/departments/{id}", tags=["Departments"])
def delete_department(id: int, db: Session = Depends(get_db)):
    department = get_department_or_404(db, id)
    if department.employees:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Cannot delete: {len(department.employees)} employee(s) still belong "
            "to this department. Move or delete them first.",
        )
    db.delete(department)
    db.commit()
    return {"message": f"Department {id} deleted successfully"}


# ------------------------------------------------------------
# 6. EMPLOYEE CRUD
# ------------------------------------------------------------
@app.post("/employees", response_model=EmployeeOut,
          status_code=status.HTTP_201_CREATED, tags=["Employees"])
def add_employee(payload: EmployeeCreate, db: Session = Depends(get_db)):
    ensure_email_free(db, payload.email)
    get_department_or_404(db, payload.department_id)
    data = payload.model_dump()
    if data["hire_date"] is None:
        data["hire_date"] = date.today()
    employee = Employee(**data)
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


@app.get("/employees", response_model=List[EmployeeOut], tags=["Employees"])
def get_all_employees(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return db.query(Employee).order_by(Employee.id).offset(skip).limit(limit).all()


# NOTE: this route has a different path depth from /employees/{id},
# so there is no clash between the two.
@app.get("/employees/department/{name}", response_model=List[EmployeeOut],
         tags=["Employees"])
def get_employees_by_department(name: str, db: Session = Depends(get_db)):
    employees = (
        db.query(Employee)
        .join(Department)
        .filter(func.lower(Department.name) == name.lower())
        .order_by(Employee.id)
        .all()
    )
    if not employees:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            f"No employees found in department '{name}'")
    return employees


@app.get("/employees/{id}", response_model=EmployeeOut, tags=["Employees"])
def get_employee_by_id(id: int, db: Session = Depends(get_db)):
    return get_employee_or_404(db, id)


@app.put("/employees/{id}", response_model=EmployeeOut, tags=["Employees"])
def update_employee(id: int, payload: EmployeeUpdate, db: Session = Depends(get_db)):
    employee = get_employee_or_404(db, id)
    changes = payload.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No fields provided to update")
    if "email" in changes and changes["email"] is not None:
        ensure_email_free(db, changes["email"], exclude_id=id)
    if "department_id" in changes and changes["department_id"] is not None:
        get_department_or_404(db, changes["department_id"])

    for field, value in changes.items():
        if value is not None:
            setattr(employee, field, value)

    db.commit()
    db.refresh(employee)
    return employee


@app.delete("/employees/{id}", tags=["Employees"])
def delete_employee(id: int, db: Session = Depends(get_db)):
    employee = get_employee_or_404(db, id)
    db.delete(employee)  # attendance rows are removed through the cascade
    db.commit()
    return {"message": f"Employee {id} deleted successfully"}


# ------------------------------------------------------------
# 7. ATTENDANCE
# ------------------------------------------------------------
@app.post("/attendance/{id}", response_model=AttendanceOut,
          status_code=status.HTTP_201_CREATED, tags=["Attendance"])
def mark_attendance(
    id: int,
    payload: Optional[AttendanceCreate] = None,
    db: Session = Depends(get_db),
):
    """Mark attendance for an employee. Body is optional: defaults to Present, today."""
    payload = payload or AttendanceCreate()
    get_employee_or_404(db, id)

    already = (
        db.query(Attendance)
        .filter(Attendance.employee_id == id,
                Attendance.attendance_date == payload.attendance_date)
        .first()
    )
    if already:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Attendance already marked for {payload.attendance_date}",
        )

    record = Attendance(
        employee_id=id,
        attendance_date=payload.attendance_date,
        status=payload.status,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@app.get("/attendance", response_model=List[AttendanceOut], tags=["Attendance"])
def get_attendance_records(
    employee_id: Optional[int] = None,
    attendance_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Attendance)
    if employee_id is not None:
        query = query.filter(Attendance.employee_id == employee_id)
    if attendance_date is not None:
        query = query.filter(Attendance.attendance_date == attendance_date)
    return query.order_by(Attendance.attendance_date.desc(), Attendance.id).all()


# ------------------------------------------------------------
# 7b. VACATIONS
# ------------------------------------------------------------
@app.get("/vacations", response_model=List[VacationOut], tags=["Vacations"])
def get_vacations(db: Session = Depends(get_db)):
    return db.query(Vacation).order_by(Vacation.vacation_date).all()


@app.post("/vacations", response_model=VacationOut,
          status_code=status.HTTP_201_CREATED, tags=["Vacations"])
def add_vacation(payload: VacationCreate, db: Session = Depends(get_db)):
    existing = db.query(Vacation).filter(Vacation.vacation_date == payload.vacation_date).first()
    if existing:
        existing.name = payload.name.strip()
        db.commit()
        db.refresh(existing)
        return existing
    vacation = Vacation(vacation_date=payload.vacation_date, name=payload.name.strip())
    db.add(vacation)
    db.commit()
    db.refresh(vacation)
    return vacation


@app.delete("/vacations/{id}", tags=["Vacations"])
def delete_vacation(id: int, db: Session = Depends(get_db)):
    vacation = db.get(Vacation, id)
    if vacation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vacation not found")
    db.delete(vacation)
    db.commit()
    return {"message": f"Vacation '{vacation.name}' removed"}


# ------------------------------------------------------------
# 7c. EMPLOYEE (USER) PORTAL
# ------------------------------------------------------------
def _ensure_payslips(db: Session, employee: Employee) -> List[Payroll]:
    existing = (
        db.query(Payroll)
        .filter(Payroll.employee_id == employee.id)
        .order_by(Payroll.year.desc(), Payroll.month.desc())
        .all()
    )
    if existing:
        return existing

    # Generate last 3 monthly payslips derived from the employee's salary
    today_dt = date.today()
    y, m = today_dt.year, today_dt.month
    basic = round(employee.salary * 0.70, 2)
    allowances = round(employee.salary * 0.30, 2)
    deductions = round(employee.salary * 0.10, 2)
    net = round(basic + allowances - deductions, 2)

    created = []
    for offset in range(3):
        yy, mm = y, m - offset
        while mm <= 0:
            mm += 12
            yy -= 1
        slip = Payroll(
            employee_id=employee.id,
            month=mm,
            year=yy,
            basic_pay=basic,
            allowances=allowances,
            deductions=deductions,
            net_pay=net,
            generated_at=datetime(yy, mm, min(28, today_dt.day), 10, 0),
        )
        db.add(slip)
        created.append(slip)
    db.commit()
    for s in created:
        db.refresh(s)
    return created


def _next_holiday(db: Session) -> dict:
    today_dt = date.today()
    vac = (
        db.query(Vacation)
        .filter(Vacation.vacation_date >= today_dt)
        .order_by(Vacation.vacation_date)
        .first()
    )
    if vac:
        return {
            "date": vac.vacation_date.isoformat(),
            "name": vac.name,
            "kind": "vacation",
        }
    # Fall back to next Saturday or Sunday weekend holiday
    days_ahead = 0
    while True:
        cand = today_dt + timedelta(days=days_ahead)
        if cand.weekday() in (5, 6):
            return {
                "date": cand.isoformat(),
                "name": "Saturday Holiday" if cand.weekday() == 5 else "Sunday Holiday",
                "kind": "weekend",
            }
        days_ahead += 1


@app.get("/announcements", response_model=List[AnnouncementOut], tags=["User Portal"])
def get_announcements(db: Session = Depends(get_db)):
    return db.query(Announcement).order_by(Announcement.posted_at.desc()).limit(20).all()


@app.get("/portal/resolve", response_model=PortalEmployeeOut, tags=["User Portal"])
def resolve_portal_employee(
    identifier: str = Query("user", description="Email, employee ID, or default user login"),
    db: Session = Depends(get_db),
):
    emp = None
    ident = identifier.strip()
    if ident.isdigit():
        emp = db.get(Employee, int(ident))
    if not emp and ident:
        emp = db.query(Employee).filter(func.lower(Employee.email) == ident.lower()).first()
    if not emp and USER_EMPLOYEE_ID and str(USER_EMPLOYEE_ID).isdigit():
        emp = db.get(Employee, int(USER_EMPLOYEE_ID))
    if not emp:
        emp = db.query(Employee).order_by(Employee.id).first()
    if not emp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No employee record found in database.")
    return emp


@app.get("/portal/employees/{id}/dashboard", tags=["User Portal"])
def get_portal_dashboard(id: int, db: Session = Depends(get_db)):
    emp = get_employee_or_404(db, id)
    today_dt = date.today()

    today_att = (
        db.query(Attendance)
        .filter(Attendance.employee_id == id, Attendance.attendance_date == today_dt)
        .first()
    )

    year_start = date(today_dt.year, 1, 1)
    leaves = (
        db.query(LeaveRequest)
        .filter(
            LeaveRequest.employee_id == id,
            LeaveRequest.start_date >= year_start,
            LeaveRequest.status.in_(["Approved", "Pending"]),
            LeaveRequest.leave_type != "Unpaid Leave",
        )
        .all()
    )
    used_leaves = sum(lr.days for lr in leaves)
    remaining_leaves = max(0, ANNUAL_LEAVE_QUOTA - used_leaves)

    month_start = date(today_dt.year, today_dt.month, 1)
    month_recs = (
        db.query(Attendance)
        .filter(
            Attendance.employee_id == id,
            Attendance.attendance_date >= month_start,
            Attendance.attendance_date <= today_dt,
        )
        .all()
    )
    present_days = sum(1 for r in month_recs if r.status in ("Present", "Half Day"))
    total_marked = len(month_recs)
    pct = round((present_days / total_marked) * 100) if total_marked else 0

    announcements = (
        db.query(Announcement).order_by(Announcement.posted_at.desc()).limit(10).all()
    )

    return {
        "employee": PortalEmployeeOut.model_validate(emp).model_dump(mode="json"),
        "today_attendance": AttendanceOut.model_validate(today_att).model_dump(mode="json") if today_att else None,
        "remaining_leaves": remaining_leaves,
        "used_leaves": used_leaves,
        "annual_leave_quota": ANNUAL_LEAVE_QUOTA,
        "month_attendance": {
            "present_days": present_days,
            "total_marked": total_marked,
            "percentage": pct,
            "month_label": today_dt.strftime("%B %Y"),
        },
        "upcoming_holiday": _next_holiday(db),
        "announcements": [AnnouncementOut.model_validate(a).model_dump(mode="json") for a in announcements],
    }


@app.post("/portal/employees/{id}/check-in", response_model=AttendanceOut, tags=["User Portal"])
def portal_check_in(id: int, db: Session = Depends(get_db)):
    get_employee_or_404(db, id)
    today_dt = date.today()
    now_dt = datetime.now()
    rec = (
        db.query(Attendance)
        .filter(Attendance.employee_id == id, Attendance.attendance_date == today_dt)
        .first()
    )
    if rec and rec.check_in_at:
        raise HTTPException(status.HTTP_409_CONFLICT, "Already checked in today.")
    if not rec:
        rec = Attendance(
            employee_id=id,
            attendance_date=today_dt,
            status="Present",
            marked_at=now_dt,
            check_in_at=now_dt,
        )
        db.add(rec)
    else:
        rec.check_in_at = now_dt
        rec.status = "Present"
        rec.marked_at = now_dt
    db.commit()
    db.refresh(rec)
    return rec


@app.post("/portal/employees/{id}/check-out", response_model=AttendanceOut, tags=["User Portal"])
def portal_check_out(id: int, db: Session = Depends(get_db)):
    get_employee_or_404(db, id)
    today_dt = date.today()
    now_dt = datetime.now()
    rec = (
        db.query(Attendance)
        .filter(Attendance.employee_id == id, Attendance.attendance_date == today_dt)
        .first()
    )
    if not rec or not rec.check_in_at:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please check in first.")
    if rec.check_out_at:
        raise HTTPException(status.HTTP_409_CONFLICT, "Already checked out today.")
    rec.check_out_at = now_dt
    elapsed = max(0.0, (now_dt - rec.check_in_at).total_seconds() / 3600.0)
    rec.total_hours = round(elapsed, 2)
    if rec.total_hours < 4.0:
        rec.status = "Half Day"
    db.commit()
    db.refresh(rec)
    return rec


@app.get("/portal/employees/{id}/profile", response_model=PortalEmployeeOut, tags=["User Portal"])
def get_portal_profile(id: int, db: Session = Depends(get_db)):
    return get_employee_or_404(db, id)


@app.patch("/portal/employees/{id}/profile", response_model=PortalEmployeeOut, tags=["User Portal"])
def update_portal_profile(id: int, payload: PortalProfileUpdate, db: Session = Depends(get_db)):
    emp = get_employee_or_404(db, id)
    changes = payload.model_dump(exclude_unset=True)
    for field in ("phone", "address", "emergency_contact"):
        if field in changes:
            val = changes[field]
            setattr(emp, field, val.strip() if isinstance(val, str) and val.strip() else None)
    db.commit()
    db.refresh(emp)
    return emp


@app.get("/portal/employees/{id}/leaves", response_model=List[LeaveRequestOut], tags=["User Portal"])
def get_portal_leaves(id: int, db: Session = Depends(get_db)):
    get_employee_or_404(db, id)
    return (
        db.query(LeaveRequest)
        .filter(LeaveRequest.employee_id == id)
        .order_by(LeaveRequest.created_at.desc(), LeaveRequest.id.desc())
        .all()
    )


@app.post("/portal/employees/{id}/leaves", response_model=LeaveRequestOut,
          status_code=status.HTTP_201_CREATED, tags=["User Portal"])
def apply_portal_leave(id: int, payload: LeaveRequestCreate, db: Session = Depends(get_db)):
    get_employee_or_404(db, id)
    if payload.end_date < payload.start_date:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "End date cannot be earlier than start date."
        )
    req = LeaveRequest(
        employee_id=id,
        leave_type=payload.leave_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        reason=payload.reason.strip(),
        status="Pending",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


@app.get("/portal/employees/{id}/attendance", response_model=List[AttendanceOut], tags=["User Portal"])
def get_portal_attendance(
    id: int,
    month: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
):
    get_employee_or_404(db, id)
    query = db.query(Attendance).filter(Attendance.employee_id == id)
    if month:
        y, m = map(int, month.split("-"))
        start = date(y, m, 1)
        end = date(y + (1 if m == 12 else 0), 1 if m == 12 else m + 1, 1)
        query = query.filter(Attendance.attendance_date >= start, Attendance.attendance_date < end)
    return query.order_by(Attendance.attendance_date.desc(), Attendance.id.desc()).all()


@app.get("/portal/employees/{id}/payroll", response_model=List[PayrollOut], tags=["User Portal"])
def get_portal_payroll(id: int, db: Session = Depends(get_db)):
    emp = get_employee_or_404(db, id)
    return _ensure_payslips(db, emp)


@app.get("/portal/directory", response_model=List[DirectoryOut], tags=["User Portal"])
def get_portal_directory(
    q: Optional[str] = Query(None),
    department_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Employee).join(Department)
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            Employee.name.ilike(like)
            | Employee.designation.ilike(like)
            | Employee.email.ilike(like)
            | Department.name.ilike(like)
        )
    return query.order_by(Employee.name).all()


# ------------------------------------------------------------
# 7d. ADMIN LEAVE MANAGEMENT
# ------------------------------------------------------------
@app.get("/leaves", response_model=List[AdminLeaveRequestOut], tags=["Leaves"])
def get_all_leaves(
    status_filter: Optional[str] = Query(None, alias="status", pattern="^(Pending|Approved|Rejected)$"),
    db: Session = Depends(get_db),
):
    query = db.query(LeaveRequest).join(Employee).join(Department)
    if status_filter:
        query = query.filter(LeaveRequest.status == status_filter)
    rows = query.order_by(LeaveRequest.created_at.desc(), LeaveRequest.id.desc()).all()
    # Keep Pending requests at the top for quick admin review
    rows.sort(key=lambda r: 0 if r.status == "Pending" else 1)
    return [
        AdminLeaveRequestOut(
            id=r.id,
            employee_id=r.employee_id,
            employee_name=r.employee.name,
            department_name=r.employee.department_name,
            leave_type=r.leave_type,
            start_date=r.start_date,
            end_date=r.end_date,
            days=r.days,
            reason=r.reason,
            status=r.status,
            created_at=r.created_at,
        )
        for r in rows
    ]


@app.patch("/leaves/{leave_id}", response_model=AdminLeaveRequestOut, tags=["Leaves"])
def update_leave_status(
    leave_id: int,
    payload: LeaveStatusUpdate,
    db: Session = Depends(get_db),
):
    req = db.get(LeaveRequest, leave_id)
    if req is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Leave request not found")

    req.status = payload.status

    # Sync approved leave dates into attendance so they appear on the calendar
    if payload.status == "Approved":
        cur = req.start_date
        now_dt = datetime.now()
        while cur <= req.end_date:
            att = (
                db.query(Attendance)
                .filter(
                    Attendance.employee_id == req.employee_id,
                    Attendance.attendance_date == cur,
                )
                .first()
            )
            if att:
                att.status = "Leave"
                att.marked_at = now_dt
            else:
                db.add(Attendance(
                    employee_id=req.employee_id,
                    attendance_date=cur,
                    status="Leave",
                    marked_at=now_dt,
                ))
            cur += timedelta(days=1)

    db.commit()
    db.refresh(req)
    return AdminLeaveRequestOut(
        id=req.id,
        employee_id=req.employee_id,
        employee_name=req.employee.name,
        department_name=req.employee.department_name,
        leave_type=req.leave_type,
        start_date=req.start_date,
        end_date=req.end_date,
        days=req.days,
        reason=req.reason,
        status=req.status,
        created_at=req.created_at,
    )


# ------------------------------------------------------------
# 8. SALARY + SEARCH
# ------------------------------------------------------------
@app.get("/high-salary-employees", response_model=List[EmployeeOut],
         tags=["Reports"])
def get_high_salary_employees(
    min_salary: float = Query(50000, ge=0, description="Salary threshold"),
    db: Session = Depends(get_db),
):
    return (
        db.query(Employee)
        .filter(Employee.salary >= min_salary)
        .order_by(Employee.salary.desc())
        .all()
    )


@app.get("/search-employee/{name}", response_model=List[EmployeeOut],
         tags=["Reports"])
def search_employee_by_name(name: str, db: Session = Depends(get_db)):
    employees = (
        db.query(Employee)
        .filter(Employee.name.ilike(f"%{name}%"))
        .order_by(Employee.name)
        .all()
    )
    if not employees:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            f"No employee found matching '{name}'")
    return employees