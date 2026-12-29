import time
from getpass import getpass

from app.live_source import LiveRankingSource
from app.database import Database
from app.movie_matcher import extract_title, match_movie
from app.history import already_downloaded
from app.tmdb import TMDB
from app.filters import evaluate_movie

db = Database("data/importer.db")
db.migrate()
db.init_history()

tmdb = TMDB()

source = LiveRankingSource(
    input("nCore felhasználónév: "),
    getpass("nCore jelszó: "),
    getpass("2FA (ha nincs, Enter): ")
)

try:
    candidates = source.get_candidates()

    for item in candidates:
        title, year = extract_title(item["title"])

        if already_downloaded(db, title, year):
            continue

        print(f'\n[{item["rank"]}] {item["title"]}')

        movie = match_movie(tmdb, item["title"])

        if not movie:
            print("  Nem azonosítható egyértelműen")
            continue

        print("  Film:", movie["title"])
        print("  Műfajok:", ", ".join(movie["genres"]))

        if not set(movie["genres"]) & {"action", "comedy"}:
            print("  ELUTASÍTVA: műfaj")
            continue

        time.sleep(2)

        details = source.get_details(item["torrent_id"])

        size = details["size_bytes"]

        print("  Méret:", round(size / 1e9, 2), "GB")
        print("  Felbontás:", details["resolution"])
        print("  Magyar kategória:", details["hungarian_category"])
        print("  Nyelvi jelölések:", details["language_hints"])

        accepted, reasons = evaluate_movie({
            **details,
            **movie
        })

        print("  Elfogadva:", accepted)

        for reason in reasons:
            print("  -", reason)

    print("\nÉLŐ SZŰRÉS BEFEJEZVE")

finally:
    source.close()
    tmdb.close()
    db.close()
