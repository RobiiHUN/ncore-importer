from pathlib import Path
from app.ncore_source import parse_movie_ranking


class LocalRankingSource:

    def __init__(self, path):
        self.path = Path(path)

    def get_candidates(self):
        if not self.path.is_file():
            raise FileNotFoundError(self.path)

        html = self.path.read_text(encoding="utf-8")
        candidates = parse_movie_ranking(html)

        if not candidates:
            raise ValueError("Nem található filmrangsor")

        return candidates
