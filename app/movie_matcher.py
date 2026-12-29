import re
import unicodedata


def normalize(title):
    title = unicodedata.normalize("NFKC", title)
    return re.sub(r"[\W_]+", "", title.casefold())


def extract_title(release):
    match = re.search(
        r"[._ ](19\d{2}|20\d{2})(?=[._ ]|$)",
        release
    )

    if not match:
        return None, None

    title = release[:match.start()]
    title = re.sub(r"[._]+", " ", title).strip()

    return title, int(match.group(1))


def match_movie(api, release):
    title, year = extract_title(release)

    if not title or not year:
        return None

    results = api.search(title, year)
    matches = []

    for result in results:
        result_year = result.get("release_date", "")[:4]

        titles = [
            result.get("title", ""),
            result.get("original_title", "")
        ]

        if result_year != str(year):
            continue

        if any(normalize(t) == normalize(title) for t in titles):
            matches.append(result)

    if len(matches) != 1:
        return None

    return api.get_movie(matches[0]["id"])
