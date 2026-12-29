import sqlite3
from pathlib import Path


class Database:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)

        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                torrent_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                status TEXT NOT NULL,
                reason TEXT,
                first_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_seen DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        self.conn.commit()

    def exists(self, torrent_id):
        row = self.conn.execute(
            "SELECT 1 FROM movies WHERE torrent_id = ?",
            (torrent_id,)
        ).fetchone()

        return row is not None

    def save(self, torrent_id, title, status, reason=""):
        self.conn.execute("""
            INSERT INTO movies
                (torrent_id, title, status, reason)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(torrent_id) DO UPDATE SET
                title = excluded.title,
                status = excluded.status,
                reason = excluded.reason,
                last_seen = CURRENT_TIMESTAMP
        """, (torrent_id, title, status, reason))

        self.conn.commit()

    def close(self):
        self.conn.close()

    def migrate(self):
        columns = {
            row[1] for row in
            self.conn.execute("PRAGMA table_info(movies)")
        }

        for column in ("tmdb_id", "imdb_id"):
            if column not in columns:
                self.conn.execute(
                    f"ALTER TABLE movies ADD COLUMN {column} TEXT"
                )

        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_tmdb
            ON movies(tmdb_id)
        """)

        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_imdb
            ON movies(imdb_id)
        """)

        self.conn.commit()

    def set_movie_identity(self, torrent_id, tmdb_id, imdb_id):
        self.conn.execute("""
            UPDATE movies
            SET tmdb_id = ?, imdb_id = ?
            WHERE torrent_id = ?
        """, (tmdb_id, imdb_id, torrent_id))

        self.conn.commit()

    def movie_exists(self, tmdb_id=None, imdb_id=None):
        row = self.conn.execute("""
            SELECT 1 FROM movies
            WHERE (tmdb_id = ? OR imdb_id = ?)
            AND status = 'imported'
            LIMIT 1
        """, (tmdb_id, imdb_id)).fetchone()

        return row is not None

    def init_history(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS download_history (
                normalized_title TEXT NOT NULL,
                year INTEGER NOT NULL,
                first_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (normalized_title, year)
            )
        """)
        self.conn.commit()

    def remember_movie(self, title, year):
        self.conn.execute("""
            INSERT OR IGNORE INTO download_history
            (normalized_title, year)
            VALUES (?, ?)
        """, (title, int(year)))
        self.conn.commit()

    def was_downloaded(self, title, year):
        row = self.conn.execute("""
            SELECT 1 FROM download_history
            WHERE normalized_title = ? AND year = ?
        """, (title, int(year))).fetchone()

        return row is not None

    def history_count(self):
        return self.conn.execute("""
            SELECT COUNT(*) FROM download_history
        """).fetchone()[0]
