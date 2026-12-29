from bs4 import BeautifulSoup
from app.nfo_parser import parse_nfo
from ncoreparser import Client
from app.ncore_source import parse_movie_ranking
from app.detail_adapter import convert_details


class LiveRankingSource:
    def __init__(self, username, password, twofactor=""):
        self.client = Client(timeout=20)
        self.client.login(username, password, twofactor)

    def get_candidates(self):
        response = self.client._client.get(
            "https://ncore.pro/recommended.php"
        )
        response.raise_for_status()

        candidates = parse_movie_ranking(response.text)

        if not candidates:
            raise RuntimeError("Nem található filmrangsor")

        return candidates

    def get_details(self, torrent_id):
        if not str(torrent_id).isdigit():
            raise ValueError("Érvénytelen torrent ID")

        response = self.client._client.get(
            "https://ncore.pro/torrents.php",
            params={
                "action": "details",
                "id": torrent_id
            }
        )

        response.raise_for_status()

        params = self.client._detailed_parser.get_item(
            response.text
        )

        params["id"] = torrent_id

        details = convert_details(params)

        soup = BeautifulSoup(response.text, "html.parser")
        element = soup.select_one("#nfocontent pre")

        if element is None:
            nfo_response = self.client._client.get(
                "https://ncore.pro/ajax.php",
                params={
                    "action": "nfo",
                    "id": torrent_id,
                    "details": "1"
                },
                headers={
                    "X-Requested-With": "XMLHttpRequest",
                    "Referer": (
                        "https://ncore.pro/torrents.php"
                        f"?action=details&id={torrent_id}"
                    )
                }
            )

            nfo_response.raise_for_status()

            nfo_soup = BeautifulSoup(
                nfo_response.text,
                "html.parser"
            )

            element = nfo_soup.select_one("pre")

        details["nfo_found"] = element is not None

        if element:
            nfo = parse_nfo(element.get_text())

            for key, value in nfo.items():
                if value is not None:
                    details[key] = value

        return details

    def close(self):
        self.client._client.close()
