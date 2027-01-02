import io, os, re, secrets, sqlite3
from datetime import datetime, timedelta
import qrcode, qrcode.image.svg
import barcode
from barcode.writer import SVGWriter
from flask import Flask, render_template, request, session, jsonify, g
from werkzeug.security import generate_password_hash as hp, check_password_hash as cp

def secret_key():
    if not os.path.exists("secret.key"):
        with open("secret.key", "w") as f: f.write(secrets.token_hex(32))
    with open("secret.key") as f: return f.read()

app = Flask(__name__, static_folder="static")
app.config.update(SECRET_KEY=secret_key(), SESSION_COOKIE_SAMESITE="Strict", MAX_CONTENT_LENGTH=2_000_000)
DB, FEE = "cinewave.db", 30
ROWS, COLS, PREMIUM = "ABCDEF", 10, "EF"

def connect():
    c = sqlite3.connect(DB, timeout=10); c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON"); return c
def db():
    if "db" not in g: g.db = connect()
    return g.db
@app.teardown_appcontext
def close(_):
    if "db" in g: g.db.close()
def q(sql, *a): return [dict(r) for r in db().execute(sql, a)]
def fail(msg, code=400): return jsonify(error=msg), code

def add_shows(c, movie_id):
    for d in range(5):
        day = (datetime.now() + timedelta(days=d)).strftime("%Y-%m-%d")
        for theatre, t, price in (("Prasads, Necklace Road", "10:00", 180), ("PVR, Banjara Hills", "14:30", 220),
                                  ("AMB Cinemas, Gachibowli", "18:30", 250), ("PVR, Banjara Hills", "21:45", 230)):
            c.execute("INSERT OR IGNORE INTO shows(movie_id,theatre,starts,price) VALUES(?,?,?,?)",
                      (movie_id, theatre, f"{day} {t}", price))

FILMS = """Baahubali: The Beginning|2015|Telugu|Action
Baahubali 2: The Conclusion|2017|Telugu|Action
RRR|2022|Telugu|Action
Pushpa: The Rise|2021|Telugu|Action
Eega|2012|Telugu|Fantasy
Premalu|2024|Malayalam|Comedy
Manjummel Boys|2024|Malayalam|Thriller
Anweshippin Kandethum|2024|Malayalam|Thriller
Bramayugam|2024|Malayalam|Horror
Aavesham|2024|Malayalam|Comedy
Aadujeevitham|2024|Malayalam|Drama
ARM|2024|Malayalam|Action
Kishkindha Kaandam|2024|Malayalam|Thriller
Guruvayoor Ambalanadayil|2024|Malayalam|Comedy
Varshangalkku Shesham|2024|Malayalam|Drama
Jersey|2019|Telugu|Drama
3 Idiots|2009|Hindi|Comedy
Dangal|2016|Hindi|Drama
Jawan|2023|Hindi|Action
Lagaan|2001|Hindi|Drama
Vikram|2022|Tamil|Thriller
Jai Bhim|2021|Tamil|Drama
K.G.F: Chapter 2|2022|Kannada|Action
Kantara|2022|Kannada|Thriller
Drishyam|2013|Malayalam|Thriller
Interstellar|2014|English|Sci-Fi
Inception|2010|English|Sci-Fi
The Dark Knight|2008|English|Action
Avatar|2009|English|Sci-Fi
Oppenheimer|2023|English|Drama"""

def slug(t): return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")

def init_db():
    c = connect()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, name TEXT, password TEXT, admin INT DEFAULT 0);
    CREATE TABLE IF NOT EXISTS movies(id INTEGER PRIMARY KEY, title TEXT UNIQUE, genre TEXT, language TEXT, minutes INT, rating REAL, poster TEXT, about TEXT, cast_names TEXT);
    CREATE TABLE IF NOT EXISTS shows(id INTEGER PRIMARY KEY, movie_id INT REFERENCES movies ON DELETE CASCADE, theatre TEXT, starts TEXT, price INT, UNIQUE(movie_id,theatre,starts));
    CREATE TABLE IF NOT EXISTS bookings(id TEXT PRIMARY KEY, user_id INT REFERENCES users, movie TEXT, theatre TEXT, starts TEXT, seats TEXT, total INT, method TEXT, status TEXT DEFAULT 'Confirmed');
    CREATE TABLE IF NOT EXISTS booking_seats(show_id INT, seat TEXT, booking_id TEXT REFERENCES bookings, UNIQUE(show_id,seat));
    """)
    for t, col in (("users", "email"), ("users", "mobile"), ("movies", "release_date"), ("bookings", "booked_at")):
        if col not in [r["name"] for r in c.execute(f"PRAGMA table_info({t})")]:
            c.execute(f"ALTER TABLE {t} ADD COLUMN {col} TEXT DEFAULT ''")
    for u, n, p, a in (("admin", "Admin", "admin123", 1), ("user", "Movie Fan", "user123", 0)):
        c.execute("INSERT OR IGNORE INTO users(username,name,password,admin) VALUES(?,?,?,?)", (u, n, hp(p), a))
    if c.execute("PRAGMA user_version").fetchone()[0] < 2:
        for line in FILMS.splitlines():
            title, _, lang, genre = line.split("|")
            c.execute("INSERT OR IGNORE INTO movies(title,genre,language,minutes,rating,poster,about,cast_names) VALUES(?,?,?,0,0,'','','')", (title, genre, lang))
        c.execute("PRAGMA user_version=2")
    for r in c.execute("SELECT id,title FROM movies WHERE poster=''").fetchall():
        url = f"/static/posters/{slug(r['title'])}.svg"
        if os.path.exists(app.root_path + url):
            c.execute("UPDATE movies SET poster=? WHERE id=?", (url, r["id"]))
    for r in c.execute("SELECT id FROM movies").fetchall(): add_shows(c, r["id"])
    c.commit(); c.close()

@app.before_request
def guard():
    if request.method == "POST" and not request.is_json: return fail("JSON required", 415)
    if request.path.startswith("/api/") and request.path not in ("/api/login", "/api/register") and "uid" not in session:
        return fail("Please sign in", 401)

def barcode_svg(text):
    out = io.BytesIO()
    barcode.Code128(text, writer=SVGWriter()).write(out, {"module_width": 0.33, "module_height": 12, "quiet_zone": 4, "font_size": 8, "text_distance": 4})
    return out.getvalue().decode()

def me(): return q("SELECT id,name,username,admin FROM users WHERE id=?", session["uid"])[0]

@app.get("/")
def home(): return render_template("index.html")

@app.post("/api/login")
def login():
    d = request.get_json()
    u = q("SELECT * FROM users WHERE username=?", str(d.get("username", "")).strip().lower())
    if not u or not cp(u[0]["password"], str(d.get("password", ""))): return fail("Wrong user ID or password", 401)
    session.clear(); session["uid"] = u[0]["id"]; session.permanent = bool(d.get("remember")); return jsonify(me())

@app.post("/api/register")
def register():
    d = request.get_json()
    name, email, mobile, pw = (str(d.get(k, "")).strip() for k in ("name", "email", "mobile", "password"))
    email = email.lower()
    if not name or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email): return fail("Enter your name and a valid email")
    if not re.fullmatch(r"\+?\d{10,13}", mobile): return fail("Enter a valid mobile number")
    if len(pw) < 8: return fail("Password needs at least 8 characters")
    try:
        cur = db().execute("INSERT INTO users(username,name,password,email,mobile) VALUES(?,?,?,?,?)", (email, name, hp(pw), email, mobile))
    except sqlite3.IntegrityError: return fail("That email already has an account")
    db().commit(); session.clear(); session["uid"] = cur.lastrowid; return jsonify(me())

@app.post("/api/logout")
def logout(): session.clear(); return jsonify(ok=True)

@app.get("/api/me")
def whoami(): return jsonify(me())

@app.get("/api/movies")
def movies(): return jsonify(q("SELECT * FROM movies ORDER BY rating DESC"))

@app.post("/api/movies")
def new_movie():
    if not me()["admin"]: return fail("Admins only", 403)
    d = request.get_json()
    try:
        v = [str(d[k]).strip() for k in ("title", "genre", "language")]
        mins, rating = int(d["minutes"]), float(d["rating"])
        poster = str(d.get("poster", ""))
        if poster and not poster.startswith(("https://", "data:image/jpeg;base64,")): raise ValueError
        if not all(v) or mins <= 0 or not 0 <= rating <= 10: raise ValueError
        cur = db().execute("INSERT INTO movies(title,genre,language,minutes,rating,poster,about,cast_names) VALUES(?,?,?,?,?,?,?,?)",
            (*v, mins, rating, poster, str(d.get("about", "")), str(d.get("cast_names", ""))))
        db().execute("UPDATE movies SET release_date=? WHERE id=?", (str(d.get("release_date", "")), cur.lastrowid))
    except (KeyError, ValueError, sqlite3.IntegrityError):
        return fail("Check the fields; the title must be new")
    add_shows(db(), cur.lastrowid); db().commit(); return jsonify(id=cur.lastrowid)

@app.post("/api/movies/<int:i>/poster")
def set_poster(i):
    if not me()["admin"]: return fail("Admins only", 403)
    p = str(request.get_json().get("poster", ""))
    if not p.startswith("data:image/jpeg;base64,"): return fail("Choose an image file")
    db().execute("UPDATE movies SET poster=? WHERE id=?", (p, i)); db().commit(); return jsonify(ok=True)

@app.put("/api/movies/<int:i>")
def edit_movie(i):
    if not me()["admin"]: return fail("Admins only", 403)
    d = request.get_json()
    try:
        v = [str(d[k]).strip() for k in ("title", "genre", "language")]
        mins, rating = int(d["minutes"]), float(d["rating"])
        if not all(v) or mins <= 0 or not 0 <= rating <= 10: raise ValueError
        db().execute("UPDATE movies SET title=?,genre=?,language=?,minutes=?,rating=?,about=?,cast_names=?,release_date=? WHERE id=?",
            (*v, mins, rating, str(d.get("about", "")), str(d.get("cast_names", "")), str(d.get("release_date", "")), i))
    except (KeyError, ValueError, sqlite3.IntegrityError):
        return fail("Check the fields; the title must be new")
    db().commit(); return jsonify(ok=True)

@app.delete("/api/movies/<int:i>")
def del_movie(i):
    if not me()["admin"]: return fail("Admins only", 403)
    if q("SELECT 1 FROM booking_seats b JOIN shows s ON s.id=b.show_id WHERE movie_id=?", i):
        return fail("This movie has bookings and cannot be deleted")
    db().execute("DELETE FROM movies WHERE id=?", (i,)); db().commit(); return jsonify(ok=True)

@app.get("/api/shows/<int:i>")
def shows(i):
    return jsonify(q("SELECT * FROM shows WHERE movie_id=? AND starts>? AND substr(starts,1,10)>=COALESCE((SELECT release_date FROM movies WHERE id=?),'') ORDER BY starts", i, datetime.now().strftime("%Y-%m-%d %H:%M"), i))

@app.get("/api/seats/<int:i>")
def seats(i): return jsonify([r["seat"] for r in q("SELECT seat FROM booking_seats WHERE show_id=?", i)])

@app.post("/api/book")
def book():
    d = request.get_json(); picked = d.get("seats"); method = d.get("method")
    s = q("SELECT s.*,m.title,m.release_date FROM shows s JOIN movies m ON m.id=movie_id WHERE s.id=?", d.get("show_id"))
    if not s or s[0]["starts"] <= datetime.now().strftime("%Y-%m-%d %H:%M"): return fail("That show is no longer open")
    if s[0]["starts"][:10] < (s[0]["release_date"] or ""): return fail("This movie is not released yet")
    if not isinstance(picked, list) or not 0 < len(picked) <= 8 or len(set(map(str, picked))) != len(picked) \
       or not all(re.fullmatch(r"[A-F]([1-9]|10)", str(x)) for x in picked): return fail("Pick 1 to 8 valid seats")
    if method not in ("UPI", "Debit Card", "Credit Card", "Net Banking"): return fail("Choose a payment method")
    s = s[0]; bid = "CW" + secrets.token_hex(4).upper()
    total = sum(s["price"] + (80 if x[0] in PREMIUM else 0) + FEE for x in picked)
    try:
        with db():
            db().execute("INSERT INTO bookings(id,user_id,movie,theatre,starts,seats,total,method,booked_at) VALUES(?,?,?,?,?,?,?,?,?)",
                         (bid, session["uid"], s["title"], s["theatre"], s["starts"], ", ".join(picked), total, method, datetime.now().strftime("%Y-%m-%d %H:%M")))
            db().executemany("INSERT INTO booking_seats VALUES(?,?,?)", [(s["id"], x, bid) for x in picked])
    except sqlite3.IntegrityError:
        return fail("A seat was just taken. Pick another.", 409)
    return jsonify(id=bid)

@app.get("/api/bookings")
def bookings():
    rows = q("SELECT * FROM bookings WHERE user_id=? ORDER BY starts DESC", session["uid"])
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    customer = me()["name"]
    for r in rows:
        theatre, _, location = r["theatre"].partition(", ")
        r.update(customer_name=customer, theatre_name=theatre, location=location,
                 tickets=len(r["seats"].split(", ")), barcode=barcode_svg(r["id"]))
        if r["status"] == "Confirmed":
            if r["starts"] <= now: r["status"] = "Completed"
            else:
                out = io.BytesIO(); qrcode.make(r["id"], image_factory=qrcode.image.svg.SvgPathImage).save(out)
                r["qr"] = out.getvalue().decode()
    return jsonify(rows)

@app.post("/api/cancel/<bid>")
def cancel(bid):
    limit = (datetime.now() + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M")
    with db():
        n = db().execute("UPDATE bookings SET status='Cancelled' WHERE id=? AND user_id=? AND status='Confirmed' AND starts>?",
                         (bid, session["uid"], limit)).rowcount
        if n: db().execute("DELETE FROM booking_seats WHERE booking_id=?", (bid,))
    return jsonify(ok=True) if n else fail("Cancel at least 2 hours before the show")

@app.get("/api/admin/stats")
def stats():
    if not me()["admin"]: return fail("Admins only", 403)
    ok = "FROM bookings WHERE status='Confirmed'"
    return jsonify(
        totals=q(f"SELECT (SELECT COUNT(*) FROM movies) Movies,(SELECT COUNT(*) FROM users) Users,(SELECT COUNT(*) {ok}) Bookings,(SELECT COALESCE(SUM(total),0) {ok}) Revenue")[0],
        recent=q("SELECT id,movie,total,status FROM bookings ORDER BY rowid DESC LIMIT 5"),
        popular=q("SELECT b.movie label,COUNT(*) value,m.poster,m.rating FROM bookings b LEFT JOIN movies m ON m.title=b.movie WHERE b.status='Confirmed' GROUP BY b.movie ORDER BY value DESC LIMIT 5"),
        overview=q("SELECT COUNT(*) total,COALESCE(SUM(status='Confirmed'),0) confirmed,COALESCE(SUM(status='Cancelled'),0) cancelled FROM bookings")[0],
        revenue=q(f"SELECT substr(starts,1,10) label,SUM(total) value {ok} GROUP BY label ORDER BY label DESC LIMIT 7"),
        users=q("SELECT id,name,username,admin FROM users ORDER BY id"))

@app.post("/api/admin/reset/<int:i>")
def reset(i):
    if not me()["admin"]: return fail("Admins only", 403)
    pw = secrets.token_urlsafe(8)
    db().execute("UPDATE users SET password=? WHERE id=?", (hp(pw), i)); db().commit(); return jsonify(password=pw)

init_db()
if __name__ == "__main__":
    app.run(port=5000)