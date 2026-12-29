import logging

from app.source import LocalRankingSource
from app.qbittorrent import QBittorrent
from app.library import Library
from app.tmdb import TMDB
from app.metadata import parse_release
from app.processor import process_movie

logger = logging.getLogger(__name__)


def run_pipeline(db, source_path):
    source = LocalRankingSource(source_path)
    candidates = source.get_candidates()

    qbt = QBittorrent()
    tmdb = TMDB()

    accepted_count = 0
    rejected_count = 0
    error_count = 0

    try:
        qbt.login()
        library = Library(qbt.get_torrents())

        logger.info(
            "Rangsor: %s filmjelölt", len(candidates)
        )

        for candidate in candidates:
            try:
                release = parse_release(candidate["title"])

                metadata = {
                    **candidate,
                    "resolution": release["resolution"],
                    "size_bytes": None,
                    "languages": [],
                    "authorized": False
                }

                accepted, reasons = process_movie(
                    metadata, db, library, tmdb
                )

                if accepted:
                    accepted_count += 1
                else:
                    rejected_count += 1

                logger.info(
                    "[%s] %s | %s | %s",
                    candidate["rank"],
                    candidate["title"],
                    "ELFOGADVA" if accepted else "ELUTASÍTVA",
                    "; ".join(reasons)
                )

            except Exception:
                error_count += 1
                logger.exception(
                    "Feldolgozási hiba: %s",
                    candidate["torrent_id"]
                )

        logger.info(
            "Összesítés: %s elfogadva, %s elutasítva, %s hiba",
            accepted_count,
            rejected_count,
            error_count
        )

        return {
            "accepted": accepted_count,
            "rejected": rejected_count,
            "errors": error_count
        }

    finally:
        qbt.close()
        tmdb.close()
