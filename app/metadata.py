import re


def parse_release(title: str) -> dict:
    resolution = re.search(
        r"(?<!\d)(2160|1080|720|576|480)[pi](?!\w)",
        title,
        re.IGNORECASE
    )

    year = re.search(
        r"(?<!\d)(19\d{2}|20\d{2})(?!\d)",
        title
    )

    languages = []

    if re.search(r"\b(hun|hungarian)\b", title, re.IGNORECASE):
        languages.append("hu")

    if re.search(r"\b(eng|english)\b", title, re.IGNORECASE):
        languages.append("en")

    return {
        "release": title,
        "year": int(year.group(1)) if year else None,
        "resolution": int(resolution.group(1)) if resolution else None,
        "language_hints": languages
    }
