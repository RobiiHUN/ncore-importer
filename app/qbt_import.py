import time
import yaml
from pathlib import Path

from app.filters import evaluate_movie
from app.torrent_meta import inspect_torrent


def queue_approved(
    qbt,
    candidate,
    torrent_file,
    expected_hash,
    router_tag,
    dry_run=True
):
    accepted, reasons = evaluate_movie(candidate)

    if not accepted:
        raise ValueError("; ".join(reasons))

    if not router_tag or "," in router_tag:
        raise ValueError("Érvénytelen tárhelykezelő címke")

    expected_hash = expected_hash.lower()

    if qbt.torrent_exists(expected_hash):
        return "duplicate"

    content = Path(torrent_file).read_bytes()
    metadata = inspect_torrent(content)

    if metadata["info_hash"] != expected_hash:
        raise ValueError("Torrent hash eltérés")

    if metadata["sha256"] != candidate["approval"]["sha256"]:
        raise ValueError("Torrentfájl megváltozott")

    if not 0 < metadata["size_bytes"] <= max_torrent_size():
        raise ValueError("Torrentméret meghaladja a korlátot")

    if dry_run:
        return "dry-run"

    config_path = (
        Path(__file__).resolve().parent.parent
        / "config/config.yaml"
    )

    config = yaml.safe_load(config_path.read_text())
    save_path = config["qbittorrent"].get("save_path", "")

    if not isinstance(save_path, str):
        raise ValueError("Invalid qBittorrent save path")

    options = {
        "stopped": "true",
        "autoTMM": "false",
        "useDownloadPath": "false",
        "seedMode": "false"
    }

    if save_path.strip():
        options["savepath"] = save_path

    response = qbt.client.post(
        "/api/v2/torrents/add",
        data=options,
        files={
            "torrents": (
                "approved.torrent",
                content,
                "application/x-bittorrent"
            )
        }
    )

    response.raise_for_status()

    for _ in range(30):
        torrent = next(
            (
                t for t in qbt.get_torrents()
                if t["hash"].lower() == expected_hash
            ),
            None
        )

        if (
            torrent
            and int(torrent.get("total_size", 0)) > 0
            and torrent.get("state") in (
                "stoppedDL", "pausedDL",
                "stoppedUP", "pausedUP"
            )
        ):
            break

        time.sleep(1)
    else:
        raise RuntimeError("Import nem igazolható")

    size = int(torrent.get("total_size", 0))

    if not 0 < size <= max_torrent_size():
        raise RuntimeError("Érvénytelen torrentméret")

    if torrent.get("state") not in (
        "stoppedDL", "pausedDL",
        "stoppedUP", "pausedUP"
    ):
        raise RuntimeError("Nem megállított torrent")

    response = qbt.client.post(
        "/api/v2/torrents/addTags",
        data={
            "hashes": expected_hash,
            "tags": f"ncore-ajanlo,{router_tag}"
        }
    )

    response.raise_for_status()

    return "queued"


def max_torrent_size():
    config = yaml.safe_load(
        (
            Path(__file__).resolve().parent.parent
            / "config/config.yaml"
        ).read_text()
    )

    limit = config["filters"]["max_size_bytes"]

    if type(limit) is not int or limit <= 0:
        raise ValueError("Invalid torrent size limit")

    return limit

