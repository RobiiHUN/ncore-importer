from dotenv import load_dotenv
load_dotenv("/app/.env")

import re
import os
import sys
import time
import yaml
from pathlib import Path
from getpass import getpass

from app.quiet_hours import is_quiet
from app.database import Database
from app.live_source import LiveRankingSource
from app.tmdb import TMDB
from app.movie_matcher import extract_title, match_movie
from app.history import already_downloaded
from app.qbittorrent import QBittorrent
from app.library import Library
from app.filters import evaluate_movie
from app.selector import select_best, candidate_score
from app.authorization import get_approval
from app.qbt_import import queue_approved
from app.source_import import import_from_source, TorrentTooLarge

ROOT = Path(__file__).resolve().parent.parent
config = yaml.safe_load(
    (ROOT / "config/config.yaml").read_text()
)

db_path = os.getenv("IMPORTER_DB", "data/importer.db")
dry_run = config["import"]["dry_run"]

if "--dry-run" in sys.argv:
    if "--execute-one" in sys.argv:
        sys.exit("A ket kapcsolo egyutt nem hasznalhato")
    dry_run = True

if "--execute-one" in sys.argv:
    dry_run = False

if is_quiet():
    print("Éjszakai nyugalmi időszak")
    sys.exit(0)

db = Database(db_path)
db.migrate()
db.init_history()

tmdb = TMDB()
qbt = QBittorrent()

if "--scheduled" in sys.argv:
    source = LiveRankingSource(
        os.environ["NCORE_USERNAME"],
        os.environ["NCORE_PASSWORD"]
    )
else:
    source = LiveRankingSource(
        input("nCore felhasználónév: "),
        getpass("nCore jelszó: "),
        getpass("2FA (ha nincs, Enter): ")
    )

from collections import Counter

qualified = []
stats = Counter()

def reject(item, reason):
    stats["rejected"] += 1
    stats["reason:" + reason] += 1
    print("KIHAGYVA:", item["title"], "|", reason)


try:
    qbt.login()
    library = Library(qbt.get_torrents())

    for item in source.get_candidates():
        if is_quiet():
            break

        stats["examined"] += 1
        print("VIZSGALAT:", item["title"])
        title, year = extract_title(item["title"])

        if already_downloaded(db, title, year):
            reject(item, 'Korabban letoltott film')
            continue

        time.sleep(2)

        details = source.get_details(item["torrent_id"])

        imdb = details.get("imdb_id")

        movie = (
            tmdb.find_imdb(imdb)
            if imdb
            else match_movie(tmdb, item["title"])
        )

        if not movie:
            reject(item, "TMDb azonositas sikertelen")
            print("KIHAGYVA:", item["title"])
            print("   Nem azonosítható egyértelműen a TMDb-ben")
            continue

        if already_downloaded(db, movie["title"], movie["year"]):
            reject(item, 'Korabban letoltott magyar cim')
            continue

        if already_downloaded(db, movie["original_title"], movie["year"]):
            reject(item, 'Korabban letoltott eredeti cim')
            continue

        if library.contains(movie["title"], movie["year"]):
            reject(item, 'Mar megtalalhato a konyvtarban')
            continue

        if library.contains(movie["original_title"], movie["year"]):
            reject(item, 'Mar megtalalhato eredeti cimmel')
            continue

        if db.movie_exists(movie["tmdb_id"], movie["imdb_id"]):
            reject(item, 'Mar szerepel az adatbazisban')
            continue

        candidate = {**item, **details, **movie}

        release_name = item["title"]

        if not candidate.get("languages"):
            if re.search(
                r"(?<![a-z0-9])(?:hun|hungarian)(?![a-z0-9])",
                release_name,
                re.IGNORECASE
            ):
                candidate["languages"] = ["hu"]
                candidate["language_source"] = "release_name"

        approval = get_approval(
            item["torrent_id"], db_path
        )

        candidate["source_title"] = details["title"]

        candidate["authorized"] = (
            config["source"].get("authorized_content") is True
            or approval is not None
        )
        candidate["approval"] = approval

        accepted, reasons = evaluate_movie(candidate)

        technical_reasons = [
            r for r in reasons
            if r != "Nem igazolt letöltési jogosultság"
        ]

        if (details.get("width") or 0) > 1920:
            technical_reasons.append("Túl nagy képszélesség")

        if technical_reasons:
            stats["rejected"] += 1
            for reason in technical_reasons:
                stats["reason:" + reason] += 1
            print("KIHAGYVA:", item["title"])
            print("  ", "; ".join(technical_reasons))
            print("   Műfajok:", candidate.get("genres"))
            print("   Felbontás:", candidate.get("resolution"))
            print("   Méret:", candidate.get("size_bytes"))
            print("   Hangsávok:", candidate.get("languages"))
            continue

        qualified.append(candidate)
        stats["qualified"] += 1
        print("MEGFELELO:", item["title"])
        if candidate.get("resolution") is None:
            print("   Ismeretlen felbontas: meret alapu rangsor")


    selected = select_best(qualified)

    print("\n=== TECHNIKAILAG MEGFELELŐ FILMEK ===")

    for movie in selected:
        print(
            movie["title"],
            "|", movie["resolution"],
            "|", round(movie["size_bytes"] / 1e9, 2), "GB",
            "|", movie["languages"],
            "|", (
                "Jóváhagyva" if movie["authorized"]
                else "Jogosultság ellenőrzésére vár"
            )
        )

    print("\nMegfelelő egyedi filmek:", len(selected))

    approved = select_best([
        c for c in qualified if c["authorized"]
    ])

    print("\n=== ENGEDÉLYEZETT IMPORTOK ===")

    if "--execute-one" in sys.argv:
        approved = approved[:1]

    if "--dry-run" in sys.argv:
        print("TESZTMOD: importalas nem tortenik")
        stats["dry_run"] = len(approved)
        approved = []

    if approved and not dry_run:
        print("IMPORT_PHASE_STARTED", flush=True)

    for movie in approved:

        variants = sorted(
            [
                c for c in qualified
                if c["tmdb_id"] == movie["tmdb_id"]
                and c["authorized"]
            ],
            key=candidate_score,
            reverse=True
        )

        for variant in variants:
            if is_quiet():
                break

            try:
                if config["source"].get("authorized_content") is True:
                    status = import_from_source(
                        source=source,
                        qbt=qbt,
                        candidate=variant,
                        router_tag=config["qbittorrent"]["router_tag"],
                        dry_run=dry_run
                    )
                else:
                    approval = variant["approval"]

                    status = queue_approved(
                        qbt=qbt,
                        candidate=variant,
                        torrent_file=approval["path"],
                        expected_hash=approval["info_hash"],
                        router_tag=config["qbittorrent"]["router_tag"],
                        dry_run=dry_run
                    )

                print(
                    variant["title"],
                    variant["resolution"],
                    "|", status
                )

                stats["import:" + str(status)] += 1
                break

            except TorrentTooLarge:
                stats["import:too_large"] += 1
                print("Túl nagy, kisebb változat keresése")
                continue

            except Exception as error:
                stats["import:error"] += 1
                print(
                    variant["title"],
                    "| IMPORT HIBA |",
                    type(error).__name__
                )
                break

    print("\n=== FILMVALOGATAS OSSZESITES ===")
    print("Megvizsgalt torrentek:", stats["examined"])
    print("Elutasitott torrentek:", stats["rejected"])
    print("Megfelelo torrentek:", stats["qualified"])
    print("Megfelelo egyedi filmek:", len(selected))
    print("Engedelyezett filmek:",
          len(approved) + stats["dry_run"])

    for key, value in sorted(stats.items()):
        if key.startswith("reason:"):
            print(key[7:], ":", value)

    print("Sikeresen sorba allitva:", stats["import:queued"])
    print("Duplikaciok:", stats["import:duplicate"])
    print("Meretkorlat miatt kihagyott:", stats["import:too_large"])
    print("Importhibak:", stats["import:error"])

    for key, value in sorted(stats.items()):
        if key.startswith("import:"):
            print(key, ":", value)

    print("=== OSSZESITES VEGE ===")


finally:
    source.close()
    tmdb.close()
    qbt.close()
    db.close()
