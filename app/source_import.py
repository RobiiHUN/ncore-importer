import yaml
from pathlib import Path
from tempfile import TemporaryDirectory

from app.torrent_meta import inspect_torrent
from app.qbt_import import queue_approved


class TorrentTooLarge(Exception):
    pass


def import_from_source(
    source,
    qbt,
    candidate,
    router_tag,
    dry_run=True
):
    if candidate.get("authorized") is not True:
        raise PermissionError("Nem engedélyezett tartalom")

    if dry_run:
        return "dry-run"

    torrent_id = str(candidate["torrent_id"])

    torrent = source.client.get_torrent(torrent_id)

    if str(torrent["id"]) != torrent_id:
        raise ValueError("Torrentazonosító eltérés")

    title = str(torrent["title"])

    if title != candidate["source_title"]:
        raise ValueError("A kiadás neve megváltozott")

    if "/" in title or "\\" in title or "\x00" in title:
        raise ValueError("Érvénytelen fájlnév")

    with TemporaryDirectory() as directory:
        source.client.download(torrent, directory)

        files = list(Path(directory).glob("*.torrent"))

        if len(files) != 1:
            raise RuntimeError("Torrentfájl nem található")

        path = files[0]
        metadata = inspect_torrent(path.read_bytes())

        if metadata["size_bytes"] > max_torrent_size():
            raise TorrentTooLarge()

        if metadata["size_bytes"] <= 0:
            raise ValueError("Érvénytelen méret")

        candidate = dict(candidate)

        candidate["size_bytes"] = metadata["size_bytes"]
        candidate["approval"] = metadata

        return queue_approved(
            qbt=qbt,
            candidate=candidate,
            torrent_file=path,
            expected_hash=metadata["info_hash"],
            router_tag=router_tag,
            dry_run=False
        )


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

