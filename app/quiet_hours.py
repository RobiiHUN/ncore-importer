import os
import time
import yaml

from datetime import datetime, timedelta, time as clock
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo(os.getenv("TZ", "Europe/Budapest"))

ROOT = Path(__file__).resolve().parent.parent


def settings():
    config = yaml.safe_load(
        (ROOT / "config/config.yaml").read_text()
    )

    quiet = config["scheduler"].get("quiet_hours", {})

    return (
        quiet.get("enabled", True),
        clock.fromisoformat(quiet.get("start", "22:00")),
        clock.fromisoformat(quiet.get("end", "08:00"))
    )


def is_quiet(at=None):
    enabled, start, end = settings()

    if not enabled or start == end:
        return False

    now = (at or datetime.now(TZ)).time()

    if start < end:
        return start <= now < end

    return now >= start or now < end


def next_allowed(at):
    if not is_quiet(at):
        return at

    _, start, end = settings()

    target = at.replace(
        hour=end.hour,
        minute=end.minute,
        second=end.second,
        microsecond=0
    )

    if target <= at:
        target += timedelta(days=1)

    return target


def wait_until_day():
    while is_quiet():
        time.sleep(15)
