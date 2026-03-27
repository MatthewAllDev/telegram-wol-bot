import os
from pathlib import Path
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Config:
    bot_token: str
    superadmins: List[int]
    scan_interval: int
    scan_cidr: str
    database_path: str
    log_path: str
    log_max_bytes: int
    log_backup_count: int


def _parse_superadmins(raw: str) -> List[int]:
    if not raw:
        return []
    result: List[int] = []
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        try:
            result.append(int(item))
        except ValueError:
            continue
    return result


def load_config() -> Config:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token:
        raise RuntimeError("BOT_TOKEN is required")

    superadmins = _parse_superadmins(os.getenv("SUPERADMINS", ""))
    scan_interval = int(os.getenv("SCAN_INTERVAL", "30"))
    scan_cidr = os.getenv("SCAN_CIDR", "").strip()

    database_path = os.getenv("DATABASE_PATH", "")
    log_path = os.getenv("LOG_PATH", "")

    if not database_path:
        database_path = "./data/bot.db"
    if not log_path:
        log_path = "./logs/bot.log"

    if database_path.startswith("/data") and not Path("/data").exists():
        database_path = "./data/bot.db"
    if log_path.startswith("/logs") and not Path("/logs").exists():
        log_path = "./logs/bot.log"
    log_max_bytes = int(os.getenv("LOG_MAX_BYTES", str(10 * 1024 * 1024)))
    log_backup_count = int(os.getenv("LOG_BACKUP_COUNT", "5"))

    return Config(
        bot_token=bot_token,
        superadmins=superadmins,
        scan_interval=scan_interval,
        scan_cidr=scan_cidr,
        database_path=database_path,
        log_path=log_path,
        log_max_bytes=log_max_bytes,
        log_backup_count=log_backup_count,
    )
