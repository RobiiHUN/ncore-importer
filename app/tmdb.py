import os
import httpx
from dotenv import load_dotenv

load_dotenv()

GENRES = {
    28: "action",
    35: "comedy"
}


class TMDB:
    def __init__(self):
        token = os.getenv("TMDB_TOKEN")

        if not token:
            raise RuntimeError("Hiányzik a TMDB_TOKEN")

        self.client = httpx.Client(
            base_url="https://api.themoviedb.org/3",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json"
            },
            timeout=15
        )

    def search(self, title, year=None):
        params = {
            "query": title,
            "language": "en-US",
            "include_adult": "false"
        }

        if year:
            params["year"] = year

        response = self.client.get(
            "/search/movie",
            params=params
        )

        response.raise_for_status()
        return response.json().get("results", [])

    def get_movie(self, tmdb_id):
        response = self.client.get(
            f"/movie/{tmdb_id}",
            params={"language": "en-US"}
        )

        response.raise_for_status()
        data = response.json()

        return {
            "tmdb_id": data["id"],
            "imdb_id": data.get("imdb_id"),
            "title": data["title"],
            "original_title": data["original_title"],
            "year": data.get("release_date", "")[:4],
            "genres": [
                GENRES.get(g["id"], g["name"].lower())
                for g in data.get("genres", [])
            ]
        }

    def close(self):
        self.client.close()

    def find_imdb(self, imdb_id):
        response = self.client.get(
            f"/find/{imdb_id}",
            params={"external_source": "imdb_id"}
        )

        response.raise_for_status()

        movies = response.json().get("movie_results", [])

        if len(movies) != 1:
            return None

        return self.get_movie(movies[0]["id"])
