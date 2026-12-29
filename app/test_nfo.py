from getpass import getpass
from app.live_source import LiveRankingSource

source = LiveRankingSource(
    input("nCore felhasználónév: "),
    getpass("nCore jelszó: "),
    getpass("2FA (ha nincs, Enter): ")
)

try:
    details = source.get_details("4294711")

    print("NFO megtalálva:", details.get("nfo_found"))
    print("Felbontás:", details.get("resolution"))
    print("Hangsávok:", details.get("languages"))
    print("IMDb ID:", details.get("imdb_id"))

finally:
    source.close()
