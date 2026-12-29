import os
import httpx
from dotenv import load_dotenv

load_dotenv()


class QBittorrent:
    def __init__(self):
        self.url = os.environ["QBT_URL"].rstrip("/")

        self.client = httpx.Client(
            base_url=self.url,
            headers={
                "Referer": self.url,
                "Origin": self.url
            },
            timeout=30
        )

    def login(self):
        response = self.client.post(
            "/api/v2/auth/login",
            data={
                "username": os.environ["QBT_USERNAME"],
                "password": os.environ["QBT_PASSWORD"]
            }
        )

        response.raise_for_status()

        check = self.client.get("/api/v2/app/version")
        check.raise_for_status()

        return check.text

    def get_torrents(self):
        response = self.client.get(
            "/api/v2/torrents/info"
        )

        response.raise_for_status()
        return response.json()

    def torrent_exists(self, torrent_hash):
        return any(
            t["hash"].lower() == torrent_hash.lower()
            for t in self.get_torrents()
        )

    def get_categories(self):
        response = self.client.get(
            "/api/v2/torrents/categories"
        )

        response.raise_for_status()
        return response.json()

    def close(self):
        self.client.close()
