from getpass import getpass
from ncoreparser import Client
from app.ncore_source import parse_movie_ranking

username = input("nCore felhasználónév: ")
password = getpass("nCore jelszó: ")
twofactor = getpass("2FA kód (ha nincs, Enter): ")

client = Client(timeout=20)

try:
    client.login(username, password, twofactor)
    print("Bejelentkezés sikeres")

    response = client._client.get(
        "https://ncore.pro/recommended.php"
    )

    print("HTTP státusz:", response.status_code)
    response.raise_for_status()

    candidates = parse_movie_ranking(response.text)

    print("Filmrangsor bejegyzései:", len(candidates))

    if candidates:
        print("ÉLŐ ADATFORRÁS TESZT SIKERES")
    else:
        print("A rangsor nem található")

finally:
    client._client.close()
