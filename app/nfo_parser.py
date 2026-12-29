import re
import html


def parse_nfo(text):
    text = html.unescape(text)

    result = {
        "width": None,
        "height": None,
        "resolution": None,
        "languages": [],
        "imdb_id": None
    }

    dimensions = re.search(
        r"Resolution[.\s]*:\s*(\d{3,5})\s*[x×]\s*(\d{3,5})",
        text,
        re.IGNORECASE
    )

    if dimensions:
        result["width"] = int(dimensions.group(1))
        result["height"] = int(dimensions.group(2))
        result["resolution"] = result["height"]

    imdb = re.search(
        r"imdb\.com/title/(tt\d+)",
        text,
        re.IGNORECASE
    )

    if imdb:
        result["imdb_id"] = imdb.group(1)

    audio_section = False

    for line in text.splitlines():

        if re.search(
            r"\bAudio(?:\s+Information|\s*#\d+)?\s*:?\s*$",
            line.strip(" ░▒▓█▄▀■"),
            re.IGNORECASE
        ):
            audio_section = True

        if re.search(
            r"Video Information|Release Notes|Subtitles|Text #",
            line,
            re.IGNORECASE
        ):
            audio_section = False

        if not audio_section:
            continue

        language = re.search(
            r"Language[.\s]*:\s*([A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű]+)",
            line,
            re.IGNORECASE
        )

        if language:
            value = language.group(1).casefold()

            if value in ("hungarian", "magyar", "hun", "hu"):
                result["languages"].append("hu")

            elif value in ("english", "angol", "eng", "en"):
                result["languages"].append("en")

    result["languages"] = sorted(set(result["languages"]))

    return result
