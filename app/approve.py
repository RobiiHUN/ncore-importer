import os
import json
import argparse
from pathlib import Path
from app.torrent_meta import inspect_torrent

os.umask(0o077)

ROOT = Path(__file__).resolve().parent.parent

parser = argparse.ArgumentParser()

parser.add_argument("torrent_id")
parser.add_argument("torrent_file")
parser.add_argument("--rights-reference", required=True)

args = parser.parse_args()

if not args.torrent_id.isdigit():
    raise SystemExit("Érvénytelen torrentazonosító")

if not args.rights_reference.strip():
    raise SystemExit("Hiányzó jogosultsági hivatkozás")

content = Path(args.torrent_file).read_bytes()
metadata = inspect_torrent(content)

if not 0 < metadata["size_bytes"] <= 10_000_000_000:
    raise SystemExit("A torrent mérete nem megfelelő")

manifest = ROOT / "config/approved_torrents.json"

approvals = json.loads(manifest.read_text())

if args.torrent_id in approvals:
    raise SystemExit("A kiadás már regisztrálva van")

target = ROOT / "data/approved"
target.mkdir(parents=True, exist_ok=True)

destination = target / f"{args.torrent_id}.torrent"
destination.write_bytes(content)
destination.chmod(0o600)

approvals[args.torrent_id] = {
    "rights_reference": args.rights_reference,
    "info_hash": metadata["info_hash"],
    "sha256": metadata["sha256"]
}

temporary = manifest.with_suffix(".tmp")
temporary.write_text(
    json.dumps(approvals, indent=2)
)

temporary.replace(manifest)

print("Kiadás regisztrálva")
print("Méret:", round(metadata["size_bytes"] / 1e9, 2), "GB")
