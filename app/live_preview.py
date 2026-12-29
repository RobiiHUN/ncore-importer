from getpass import getpass

from app.live_source import LiveRankingSource
from app.database import Database
from app.movie_matcher import extract_title
from app.history import already_downloaded
from app.metadata import parse_release

username = input("nCore felhasználónév: ")
password = getpass("nCore jelszó: ")
twofactor = getpass("2FA (ha nincs, Enter): ")

db = Database("data/importer.db")
db.init_history()

source = LiveRankingSource(username, password, twofactor)

try:
    candidates = source.get_candidates()

    skipped = 0
    pending = 0

    for item in candidates:
        title, year = extract_title(item["title"])
        metadata = parse_release(item["title"])

        if already_downloaded(db, title, year):
            status = "KORÁBBAN LETÖLTVE"
            skipped += 1
        elif (metadata["resolution"] or 0) > 1080:
            status = "TÚL NAGY FELBONTÁS"
            skipped += 1
        else:
            status = "ELLENŐRIZENDŐ"
            pending += 1

        print(f'{item["rank"]:2}. {status} | {item["title"]}')

    print("\nÖsszes bejegyzés:", len(candidates))
    print("Kiszűrt:", skipped)
    print("További ellenőrzésre vár:", pending)

finally:
    source.close()
    db.close()
