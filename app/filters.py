from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent


def evaluate_movie(movie: dict, settings=None):
    if settings is None:
        with open(ROOT / "config/config.yaml") as f:
            settings = yaml.safe_load(f)["filters"]

    reasons = []

    allowed_genres = {
        g.lower() for g in settings["genres"]
    }

    genres = {
        str(g).lower() for g in movie.get("genres", [])
    }

    if settings["genre_match"] == "any":
        genre_ok = bool(genres & allowed_genres)
    else:
        genre_ok = allowed_genres.issubset(genres)

    if not genre_ok:
        reasons.append("Nem megfelelő műfaj")

    resolution = movie.get("resolution")

    if resolution is not None and (
        not isinstance(resolution, int)
        or not (0 < resolution <= settings["max_resolution"])
    ):
        reasons.append(
            "Nem megfelelő felbontás"
        )

    size = movie.get("size_bytes")

    if not isinstance(size, int) or not (
        0 < size <= settings["max_size_bytes"]
    ):
        reasons.append(
            "Túl nagy vagy ismeretlen fájlméret"
        )

    aliases = {
        "hun": "hu",
        "hungarian": "hu",
        "eng": "en",
        "english": "en"
    }

    languages = {
        aliases.get(str(lang).lower(), str(lang).lower())
        for lang in movie.get("languages", [])
    }

    allowed_languages = {
        lang.lower() for lang in settings["languages"]
    }

    if not languages.intersection(allowed_languages):
        reasons.append("Nincs igazolt megfelelő hangsáv")

    if movie.get("authorized") is not True:
        reasons.append("Nem igazolt letöltési jogosultság")

    return len(reasons) == 0, reasons
