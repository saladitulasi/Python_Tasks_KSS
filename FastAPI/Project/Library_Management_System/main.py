# ============================================================
# LIBRARY MANAGEMENT SYSTEM - FastAPI + MongoDB Atlas
# Based on the supplied MongoDB schema and FastAPI task sheet.
#
# Install:
#   pip install fastapi uvicorn pymongo certifi
#
# Run:
#   uvicorn library_management:app --reload
#
# Open:
#   http://127.0.0.1:8000/docs
# ============================================================

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import certifi
from bson import ObjectId
from bson.decimal128 import Decimal128
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr, Field
from pymongo import MongoClient, ASCENDING
from pymongo.errors import DuplicateKeyError, PyMongoError


app = FastAPI(title="Library Management System")


# ------------------------------------------------------------
# 1. MONGODB ATLAS CONNECTION
# ------------------------------------------------------------
# Your uploaded todo_mongo.py contains a hidden password placeholder:
# replace <db_password> with your actual MongoDB Atlas database password.
# Do not share your password publicly.
MONGO_URL = ("mongodb+srv://saladitulasi329_db_user:Tulasi2003@cluster0.o9wojzg.mongodb.net/library_management?retryWrites=true&w=majority")
client = MongoClient(
    MONGO_URL,
    tlsCAFile=certifi.where(),
    serverSelectionTimeoutMS=10000
)

db = client["library_management"]

books_collection = db["books"]
members_collection = db["members"]
issues_collection = db["book_issues"]


# ------------------------------------------------------------
# 2. CREATE INDEXES
# ------------------------------------------------------------
# Index creation is safe to repeat when the application starts.
books_collection.create_index(
    [("isbn", ASCENDING)], unique=True, sparse=True
)
books_collection.create_index([("title", ASCENDING)])
members_collection.create_index([("email", ASCENDING)], unique=True)
issues_collection.create_index([("book_id", ASCENDING), ("status", ASCENDING)])
issues_collection.create_index([("member_id", ASCENDING), ("status", ASCENDING)])
issues_collection.create_index([("due_date", ASCENDING), ("status", ASCENDING)])


# ------------------------------------------------------------
# 3. PYDANTIC MODELS
# ------------------------------------------------------------
class Book(BaseModel):
    title: str
    author: str
    isbn: str | None = None
    publisher: str | None = None
    publication_year: int | None = None
    total_copies: int = Field(ge=0)
    available_copies: int | None = None


class Member(BaseModel):
    full_name: str
    email: EmailStr
    phone: str | None = None
    address: str | None = None


class IssueBook(BaseModel):
    member_id: str
    due_date: datetime | None = None


class ReturnBook(BaseModel):
    # No request fields are required. The return date is recorded automatically.
    pass


# ------------------------------------------------------------
# 4. HELPER FUNCTIONS
# ------------------------------------------------------------
def object_id(value: str) -> ObjectId:
    """Convert a string to MongoDB ObjectId or return HTTP 400."""
    if not ObjectId.is_valid(value):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    return ObjectId(value)


def serialize_document(document):
    """Convert MongoDB values into JSON-friendly values."""
    if document is None:
        return None

    result = {}
    for key, value in document.items():
        if isinstance(value, ObjectId):
            result[key] = str(value)
        elif isinstance(value, datetime):
            result[key] = value.isoformat()
        elif isinstance(value, Decimal128):
            result[key] = float(value.to_decimal())
        else:
            result[key] = value
    return result


def get_book_or_404(book_id: str):
    book = books_collection.find_one({"_id": object_id(book_id)})
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


def get_member_or_404(member_id: str):
    member = members_collection.find_one({"_id": object_id(member_id)})
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


# ------------------------------------------------------------
# 5. HOME ROUTE
# ------------------------------------------------------------
@app.get("/")
def home():
    return {"message": "Library Management System with FastAPI and MongoDB"}


# ============================================================
# 6. MEMBER APIs
# These endpoints are included because book_issues needs member_id.
# ============================================================

@app.post("/members", status_code=201)
def add_member(member: Member):
    data = member.model_dump()
    data["created_at"] = datetime.now(timezone.utc)

    try:
        result = members_collection.insert_one(data)
    except DuplicateKeyError:
        raise HTTPException(status_code=400, detail="Email already exists")

    saved = members_collection.find_one({"_id": result.inserted_id})
    return {"message": "Member added successfully", "data": serialize_document(saved)}


@app.get("/members")
def get_all_members():
    members = [serialize_document(x) for x in members_collection.find()]
    return {"count": len(members), "data": members}


@app.get("/members/{member_id}")
def get_member(member_id: str):
    member = get_member_or_404(member_id)
    return serialize_document(member)


# ============================================================
# 7. BOOK APIs
# ============================================================

# POST /books - Add new book
@app.post("/books", status_code=201)
def add_book(book: Book):
    data = book.model_dump()

    if data["available_copies"] is None:
        data["available_copies"] = data["total_copies"]

    if data["available_copies"] < 0:
        raise HTTPException(status_code=400, detail="Available copies cannot be negative")

    if data["available_copies"] > data["total_copies"]:
        raise HTTPException(
            status_code=400,
            detail="Available copies cannot exceed total copies"
        )

    data["created_at"] = datetime.now(timezone.utc)

    try:
        result = books_collection.insert_one(data)
    except DuplicateKeyError:
        raise HTTPException(status_code=400, detail="ISBN already exists")

    saved = books_collection.find_one({"_id": result.inserted_id})
    return {"message": "Book added successfully", "data": serialize_document(saved)}


# GET /books - Get all books
@app.get("/books")
def get_all_books():
    books = [serialize_document(x) for x in books_collection.find()]
    return {"count": len(books), "data": books}


# GET /books/{id} - Get book by ID
@app.get("/books/{book_id}")
def get_book(book_id: str):
    return serialize_document(get_book_or_404(book_id))


# PUT /books/{id} - Update book details
@app.put("/books/{book_id}")
def update_book(book_id: str, updated_book: Book):
    book = get_book_or_404(book_id)
    data = updated_book.model_dump()

    # Do not allow the number of available copies to exceed total copies.
    if data["available_copies"] is None:
        currently_issued = book["total_copies"] - book["available_copies"]
        data["available_copies"] = data["total_copies"] - currently_issued

    if data["total_copies"] < 0 or data["available_copies"] < 0:
        raise HTTPException(status_code=400, detail="Copy counts cannot be negative")

    if data["available_copies"] > data["total_copies"]:
        raise HTTPException(
            status_code=400,
            detail="Available copies cannot exceed total copies"
        )

    try:
        books_collection.update_one(
            {"_id": object_id(book_id)},
            {"$set": data}
        )
    except DuplicateKeyError:
        raise HTTPException(status_code=400, detail="ISBN already exists")

    return {"message": "Book updated successfully"}


# DELETE /books/{id} - Delete book
@app.delete("/books/{book_id}")
def delete_book(book_id: str):
    book = get_book_or_404(book_id)

    active_issue = issues_collection.find_one({
        "book_id": book["_id"],
        "returned_at": None
    })
    if active_issue:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete a book while it has an active issue"
        )

    books_collection.delete_one({"_id": book["_id"]})
    return {"message": "Book deleted successfully"}


# ============================================================
# 8. ISSUE BOOK
# POST /issue-book/{id}
# ============================================================
@app.post("/issue-book/{book_id}", status_code=201)
def issue_book(book_id: str, request: IssueBook):
    book_oid = object_id(book_id)
    member_oid = object_id(request.member_id)

    if not books_collection.find_one({"_id": book_oid}):
        raise HTTPException(status_code=404, detail="Book not found")

    if not members_collection.find_one({"_id": member_oid}):
        raise HTTPException(status_code=404, detail="Member not found")

    # Atomically decrement only if at least one copy is available.
    updated_book = books_collection.find_one_and_update(
        {"_id": book_oid, "available_copies": {"$gt": 0}},
        {"$inc": {"available_copies": -1}},
        return_document=True
    )

    if not updated_book:
        raise HTTPException(status_code=400, detail="No copies available")

    issue_date = datetime.now(timezone.utc)
    due_date = request.due_date or (issue_date + timedelta(days=14))

    if due_date.tzinfo is None:
        due_date = due_date.replace(tzinfo=timezone.utc)

    if due_date <= issue_date:
        # Restore the copy if the supplied due date is invalid.
        books_collection.update_one({"_id": book_oid}, {"$inc": {"available_copies": 1}})
        raise HTTPException(status_code=400, detail="Due date must be after issue date")

    issue_data = {
        "book_id": book_oid,
        "member_id": member_oid,
        "issue_date": issue_date,
        "due_date": due_date,
        "penalty_amount": Decimal128("0"),
        "returned_at": None,
        "status": "ISSUED"
    }

    try:
        result = issues_collection.insert_one(issue_data)
    except PyMongoError:
        # Compensating update if the issue record could not be inserted.
        books_collection.update_one({"_id": book_oid}, {"$inc": {"available_copies": 1}})
        raise HTTPException(status_code=500, detail="Could not create issue record")

    saved = issues_collection.find_one({"_id": result.inserted_id})
    return {"message": "Book issued successfully", "data": serialize_document(saved)}


# ============================================================
# 9. RETURN BOOK
# POST /return-book/{id}
# Here {id} is the book issue/transaction ID.
# ============================================================
@app.post("/return-book/{issue_id}")
def return_book(issue_id: str, request: ReturnBook):
    issue_oid = object_id(issue_id)

    issue = issues_collection.find_one({"_id": issue_oid})
    if not issue:
        raise HTTPException(status_code=404, detail="Issue record not found")

    if issue.get("returned_at") is not None or issue.get("status") == "RETURNED":
        raise HTTPException(status_code=400, detail="Book has already been returned")

    returned_at = datetime.now(timezone.utc)
    due_date = issue["due_date"]

    if due_date.tzinfo is None:
        due_date = due_date.replace(tzinfo=timezone.utc)

    penalty = Decimal("50.00") if returned_at > due_date else Decimal("0.00")

    # Update only if this issue is still active, preventing a second return.
    result = issues_collection.update_one(
        {"_id": issue_oid, "returned_at": None},
        {
            "$set": {
                "returned_at": returned_at,
                "status": "RETURNED",
                "penalty_amount": Decimal128(str(penalty))
            }
        }
    )

    if result.modified_count == 0:
        raise HTTPException(status_code=400, detail="Book has already been returned")

    books_collection.update_one(
        {"_id": issue["book_id"]},
        {"$inc": {"available_copies": 1}}
    )

    updated_issue = issues_collection.find_one({"_id": issue_oid})
    return {
        "message": "Book returned successfully",
        "penalty_amount": float(penalty),
        "data": serialize_document(updated_issue)
    }


# ============================================================
# 10. AVAILABLE BOOKS
# GET /available-books
# ============================================================
@app.get("/available-books")
def get_available_books():
    books = [
        serialize_document(x)
        for x in books_collection.find({"available_copies": {"$gt": 0}})
    ]
    return {"count": len(books), "data": books}


# ============================================================
# 11. ISSUED BOOKS
# GET /issued-books
# Includes currently active loans. Overdue active loans are labelled
# OVERDUE in the response without changing their stored status.
# ============================================================
@app.get("/issued-books")
def get_issued_books():
    now = datetime.now(timezone.utc)
    issues = []

    for issue in issues_collection.find({"returned_at": None}):
        issue["status"] = "OVERDUE" if issue["due_date"] < now else "ISSUED"
        issue["book"] = books_collection.find_one({"_id": issue["book_id"]})
        issue["member"] = members_collection.find_one({"_id": issue["member_id"]})

        issue["book"] = serialize_document(issue["book"])
        issue["member"] = serialize_document(issue["member"])
        issues.append(serialize_document(issue))

    return {"count": len(issues), "data": issues}


# ============================================================
# 12. SEARCH BOOK BY TITLE
# GET /search-book/{title}
# ============================================================
@app.get("/search-book/{title}")
def search_book(title: str):
    books = [
        serialize_document(x)
        for x in books_collection.find({
            "title": {"$regex": title, "$options": "i"}
        })
    ]
    return {"count": len(books), "data": books}


# ------------------------------------------------------------
# 13. OPTIONAL: CHECK DATABASE CONNECTION
# ------------------------------------------------------------
@app.get("/db-status")
def database_status():
    try:
        client.admin.command("ping")
        return {"database": "connected", "name": "library_management"}
    except PyMongoError:
        raise HTTPException(status_code=503, detail="MongoDB connection failed")