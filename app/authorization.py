import json
import re
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def get_approval(torrent_id, db_path):
    torrent_id = str(torrent_id)

    if not torrent_id.isdigit():
        return None

    manifest = ROOT / "config/approved_torrents.json"
    if not manifest.is_file():
        return None

    approvals = json.loads(manifest.read_text())
    record = approvals.get(torrent_id)

    if not record or not record.get("rights_reference"):
        return None

    info_hash = record.get("info_hash", "").lower()
    digest = record.get("sha256", "").lower()

    if not re.fullmatch(r"[a-f0-9]{40}", info_hash):
        return None

    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        return None

    path = (
        Path(db_path).parent
        / "approved"
        / f"{torrent_id}.torrent"
    )

    if not path.is_file():
        return None

    actual_digest = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    if actual_digest != digest:
        return None

    return {
        "path": str(path),
        "info_hash": info_hash,
        "sha256": digest
    }
