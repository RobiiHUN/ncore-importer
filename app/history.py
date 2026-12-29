import logging

from app.library import Library
from app.movie_matcher import normalize

logger = logging.getLogger(__name__)


def sync_history(db, qbt):
    db.init_history()

    torrents = qbt.get_torrents()

    completed = [
        t for t in torrents
        if t.get("progress", 0) >= 1.0
    ]

    library = Library(completed)
    before = db.history_count()

    for title, year in library.movies:
        db.remember_movie(title, year)

    added = db.history_count() - before

    logger.info(
        "Előzmények: %s új, %s összes",
        added,
        db.history_count()
    )

    return added


def already_downloaded(db, title, year):
    if not title or not year:
        return False

    return db.was_downloaded(
        normalize(title),
        int(year)
    )
