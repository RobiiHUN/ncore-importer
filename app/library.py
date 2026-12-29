from app.movie_matcher import extract_title, normalize


class Library:
    def __init__(self, torrents):
        self.movies = set()

        for torrent in torrents:
            title, year = extract_title(
                torrent.get("name", "")
            )

            if title and year:
                self.movies.add(
                    (normalize(title), year)
                )

    def contains(self, title, year):
        if not title or not year:
            return False

        return (
            normalize(title),
            int(year)
        ) in self.movies

    def count(self):
        return len(self.movies)
