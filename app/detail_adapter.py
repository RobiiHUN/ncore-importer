from app.metadata import parse_release

HUNGARIAN_MOVIE_TYPES = {
    "HD_HUN",
    "SD_HUN",
    "DVD_HUN",
    "DVD9_HUN"
}


def convert_details(torrent):
    title = torrent["title"]
    release = parse_release(title)

    category = torrent["type"]
    category_name = getattr(category, "name", str(category))

    size = torrent["size"]
    size_bytes = getattr(size, "bytes", None)

    return {
        "torrent_id": str(torrent["id"]),
        "title": title,
        "category": category_name,
        "size_bytes": size_bytes,
        "resolution": release["resolution"],
        "year": release["year"],
        "language_hints": release["language_hints"],
        "hungarian_category": (
            category_name in HUNGARIAN_MOVIE_TYPES
        ),
        "languages": [],
        "authorized": False
    }
