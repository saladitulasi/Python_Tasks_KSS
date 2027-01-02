import os
from urllib.parse import quote_plus

# Set your MySQL details here, or through environment variables.
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "Tulasi2003")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "employee_db")

DATABASE_URL = f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASSWORD)}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
# Website sign-in. Set admin and user passwords here or through environment variables.
ADMIN_USER = os.getenv("EMS_ADMIN_USER") or os.getenv("EMS_USER", "admin")
ADMIN_PASSWORD = os.getenv("EMS_ADMIN_PASSWORD") or os.getenv("EMS_PASSWORD", "admin123")
USER_LOGIN = os.getenv("EMS_MEMBER_USER", "user")
USER_PASSWORD = os.getenv("EMS_MEMBER_PASSWORD", "user123")
USER_EMPLOYEE_ID = os.getenv("EMS_MEMBER_EMPLOYEE_ID")
ANNUAL_LEAVE_QUOTA = int(os.getenv("ANNUAL_LEAVE_QUOTA", "18"))
LOGIN_USER = ADMIN_USER
LOGIN_PASSWORD = ADMIN_PASSWORD
SECRET_KEY = os.getenv("SECRET_KEY") or os.urandom(32)

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
FRONTEND_ORIGINS = ["http://127.0.0.1:5000", "http://localhost:5000"]