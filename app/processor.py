from app.filters import evaluate_movie
from app.history import already_downloaded
from app.movie_matcher import match_movie


def process_movie(candidate, db, library, tmdb):
    movie = match_movie(tmdb, candidate["title"])

    if not movie:
        return False, ["Nem azonosítható egyértelműen"]

    title = movie["title"]
    year = movie["year"]

    if already_downloaded(db, title, year):
        return False, ["Korábban már letöltve"]

    if already_downloaded(db, movie["original_title"], year):
        return False, ["Korábban már letöltve"]

    if library.contains(title, year):
        return False, ["Már szerepel a qBittorrentben"]

    if library.contains(movie["original_title"], year):
        return False, ["Már szerepel a qBittorrentben"]

    if db.movie_exists(movie["tmdb_id"], movie["imdb_id"]):
        return False, ["Korábban már importálva"]

    metadata = {**candidate, **movie}

    return evaluate_movie(metadata)
