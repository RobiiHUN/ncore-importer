import re
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs


def parse_ranking(html: str) -> list:
    soup = BeautifulSoup(html, "html.parser")
    results = []

    for row in soup.find_all("div"):
        link = row.find("a", recursive=False)

        if not link:
            continue

        bar = row.find("div", recursive=False)

        if not bar:
            continue

        style = bar.get("style", "")

        if "#43a047" not in style.lower():
            continue

        width = re.search(
            r"min-width:\s*([\d.]+)px",
            style
        )

        if not width:
            continue

        params = parse_qs(
            urlparse(link.get("href", "")).query
        )

        if params.get("action") != ["details"]:
            continue

        if "id" not in params:
            continue

        results.append({
            "rank": len(results) + 1,
            "torrent_id": params["id"][0],
            "title": link.get_text(strip=True),
            "bar_width": float(width.group(1))
        })

    return results


def parse_movie_ranking(html: str) -> list:
    soup = BeautifulSoup(html, "html.parser")

    for section in soup.select("div.fobox_all"):
        heading = section.select_one(".fobox_fej")

        if not heading:
            continue

        if heading.get_text(strip=True).casefold() != "film":
            continue

        for container in section.find_all("div"):
            style = container.get("style", "")
            properties = {}

            for item in style.split(";"):
                if ":" in item:
                    key, value = item.split(":", 1)
                    properties[key.strip()] = value.strip()

            if (
                properties.get("width") == "50%"
                and properties.get("padding-left") == "16px"
            ):
                return parse_ranking(str(container))

    return []
