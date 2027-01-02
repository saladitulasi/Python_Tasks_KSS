"""Adds films. With a free TMDB API key it also fetches posters and details."""
import json, urllib.parse, urllib.request
from app import connect, add_shows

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

def get(path, **p):
    url = f"https://api.themoviedb.org/3/{path}?{urllib.parse.urlencode(p)}"
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.load(r)

key = input("TMDB API key (press Enter to skip posters): ").strip()
db = connect()
for line in FILMS.splitlines():
    title, year, lang, genre = line.split("|")
    db.execute("INSERT OR IGNORE INTO movies(title,genre,language,minutes,rating,poster,about,cast_names) VALUES(?,?,?,0,0,'','','')",
               (title, genre, lang))
    mid = db.execute("SELECT id FROM movies WHERE title=?", (title,)).fetchone()["id"]
    add_shows(db, mid)
    if key:
        try:
            hits = get("search/movie", api_key=key, query=title, primary_release_year=year)["results"]
            d = get(f"movie/{hits[0]['id']}", api_key=key, append_to_response="credits")
            poster = "https://image.tmdb.org/t/p/w500" + d["poster_path"] if d["poster_path"] else ""
            cast = ", ".join(x["name"] for x in d["credits"]["cast"][:4])
            crew = [x["name"] for x in d["credits"]["crew"] if x["job"] == "Director"]
            if crew: cast += ". Director: " + ", ".join(crew)
            db.execute("UPDATE movies SET poster=?,about=?,minutes=?,rating=?,cast_names=? WHERE id=?",
                       (poster, d["overview"], d["runtime"] or 0, round(d["vote_average"], 1), cast, mid))
            print("Poster added:", title)
        except Exception as e:
            print("Could not fetch", title, "-", e)
    db.commit()
db.close()
print("Done. The films are in the database.")