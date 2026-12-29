from dotenv import load_dotenv
load_dotenv("/app/.env")

import subprocess
import sys
import os
import time
import logging
from logging.handlers import TimedRotatingFileHandler
import argparse
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

import yaml

from app.database import Database
from app.qbittorrent import QBittorrent
from app.history import sync_history
from app.quiet_hours import is_quiet, next_allowed

ROOT = Path(__file__).resolve().parent.parent

with open(ROOT / "config/config.yaml") as f:
    config = yaml.safe_load(f)

log_dir = ROOT / "logs"
log_dir.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=config["logging"]["level"],
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        TimedRotatingFileHandler(
            log_dir / "importer.log",
            when="midnight",
            interval=1,
            backupCount=config["logging"]["retention_days"],
            encoding="utf-8"
        )
    ]
)

logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger("importer")


def publish_scheduler(state, deadline, retries):
    try:
        tz = ZoneInfo(os.getenv("TZ", "Europe/Budapest"))
        now = datetime.now(tz)
        target = None

        if deadline is not None:
            seconds = max(0, deadline - time.monotonic())
            target = datetime.fromtimestamp(
                now.timestamp() + seconds, tz
            )

            target = next_allowed(target)

        payload = {
            "state": state,
            "updated_at": now.isoformat(),
            "next_run": target.isoformat() if target else None,
            "retry_count": retries,
            "max_retries": 3,
            "interval_minutes": config["scheduler"]["interval_minutes"]
        }

        path = Path("/data/scheduler-state.json")
        temp = path.with_suffix(".tmp")
        temp.write_text(
            json.dumps(payload, ensure_ascii=False),
            encoding="utf-8"
        )
        temp.replace(path)

    except Exception as error:
        logger.warning(
            "Scheduler monitor hiba: %s",
            type(error).__name__
        )


def update_history(db):
    qbt = QBittorrent()

    try:
        qbt.login()
        sync_history(db, qbt)
    finally:
        qbt.close()


def check_recommendations(db):
    if not config["source"]["enabled"]:
        logger.info("Ajánló adatforrás kikapcsolva")
        return

    if config["source"]["type"] == "live":

        result = subprocess.run(
            [sys.executable, "-m", "app.live_select", "--scheduled"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=1800
        )

        for line in result.stdout.splitlines():
            logger.info(line)

        for line in result.stderr.splitlines():
            logger.error(line)

        if result.returncode != 0:
            logger.error(
                "Élő ellenőrzési hiba, kilépési kód: %s",
                result.returncode
            )

        if result.returncode != 0:
            if "IMPORT_PHASE_STARTED" in result.stdout:
                logger.error(
                    "Importalas kozbeni leallas: automatikus "
                    "ujraprobalkozas letiltva"
                )
                return True

        return result.returncode == 0

    if config["source"]["type"] != "local":
        logger.warning("Nem támogatott adatforrás")
        return

    if not config["import"]["dry_run"]:
        raise RuntimeError("Csak dry-run üzemmód támogatott")

    from app.pipeline import run_pipeline

    source_path = Path(config["source"]["path"])
    run_pipeline(db, source_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()

    db_path = os.getenv(
        "IMPORTER_DB",
        config["database"]["path"]
    )

    db = Database(db_path)
    db.migrate()
    db.init_history()

    history_interval = config["scheduler"][
        "history_interval_seconds"
    ]

    recommendation_interval = (
        config["scheduler"]["interval_minutes"] * 60
    )

    logger.info("Importer elindult")
    logger.info("Dry-run: %s", config["import"]["dry_run"])
    logger.info("Adatbázis: %s", db_path)
    logger.info("Mentett előzmények: %s", db.history_count())

    now = time.monotonic()
    next_history = now
    retry_count = 0
    max_retries = 3
    retry_interval = 300

    next_recommendation = (
        now if config["scheduler"]["run_on_startup"]
        else now + recommendation_interval
    )

    last_scheduler_publish = 0

    try:
        while True:
            now = time.monotonic()

            if not args.once and now - last_scheduler_publish >= 15:
                state = (
                    "Ejszakai szunet"
                    if now >= next_recommendation and is_quiet()
                    else "Ujraprobalkozas"
                    if retry_count
                    else "Varakozik"
                )

                publish_scheduler(
                    state, next_recommendation, retry_count
                )
                last_scheduler_publish = now

            if now >= next_history:
                try:
                    update_history(db)
                except Exception:
                    logger.exception("Előzménymentési hiba")

                next_history = (
                    time.monotonic() + history_interval
                )

            if now >= next_recommendation:

                if is_quiet():
                    next_recommendation = time.monotonic() + 60

                else:
                    if not args.once:
                        publish_scheduler(
                            "Futas alatt", None, retry_count
                        )

                    try:
                        success = check_recommendations(db) is not False
                    except subprocess.TimeoutExpired as error:
                        output = error.stdout or ""
                        if isinstance(output, bytes):
                            output = output.decode("utf-8", errors="replace")

                        for line in output.splitlines():
                            logger.info(line)

                        logger.error(
                            "Idotullepes: automatikus "
                            "ujraprobalkozas letiltva"
                        )
                        success = True

                    except Exception:
                        logger.exception("Ajánló ellenőrzési hiba")
                        success = True

                    if not success and retry_count < max_retries:
                        retry_count += 1
                        logger.warning(
                            "Ujraprobalkozas 5 perc mulva (%s/%s)",
                            retry_count, max_retries
                        )
                        next_recommendation = (
                            time.monotonic() + retry_interval
                        )
                    else:
                        retry_count = 0
                        next_recommendation = (
                            time.monotonic() + recommendation_interval
                        )

                    last_scheduler_publish = 0

            if args.once:
                break

            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("Importer leállítása")

    finally:
        db.close()


if __name__ == "__main__":
    main()
