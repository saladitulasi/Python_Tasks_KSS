"""REST API for the Student Management System (FastAPI + MySQL), port 5000."""
import os

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import Boolean, Column, Integer, String, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

# Set DB_PASSWORD (and others if needed) as environment variables
DATABASE_URL = URL.create(
    "mysql+pymysql",
    username=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD", "Tulasi2003"),
    host=os.getenv("DB_HOST", "localhost"),
    database=os.getenv("DB_NAME", "student_db"),
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class Student(Base):
    __tablename__ = "students"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), nullable=False, unique=True)
    course = Column(String(100), nullable=False)
    completed = Column(Boolean, nullable=False, default=False)


Base.metadata.create_all(engine)


class StudentIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    course: str = Field(min_length=1, max_length=100)
    completed: bool = False


class StudentOut(StudentIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


app = FastAPI(title="Student Management API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5001", "http://localhost:5001"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def find(db: Session, student_id: int) -> Student:
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(404, "Student not found")
    return student


def save(db: Session, student: Student) -> Student:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already exists")
    db.refresh(student)
    return student


@app.get("/api/students", response_model=list[StudentOut])
def get_students(db: Session = Depends(get_db)):
    return db.query(Student).order_by(Student.id).all()


@app.get("/api/students/{student_id}", response_model=StudentOut)
def get_student(student_id: int, db: Session = Depends(get_db)):
    return find(db, student_id)


@app.post("/api/students", response_model=StudentOut, status_code=201)
def add_student(data: StudentIn, db: Session = Depends(get_db)):
    student = Student(**data.model_dump())
    db.add(student)
    return save(db, student)


@app.put("/api/students/{student_id}", response_model=StudentOut)
def update_student(student_id: int, data: StudentIn, db: Session = Depends(get_db)):
    student = find(db, student_id)
    for key, value in data.model_dump().items():
        setattr(student, key, value)
    return save(db, student)


@app.delete("/api/students/{student_id}", status_code=204)
def delete_student(student_id: int, db: Session = Depends(get_db)):
    db.delete(find(db, student_id))
    db.commit()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", port=5000, reload=True)