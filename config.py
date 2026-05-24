from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Config:
    bot_token: str
    google_sheet_url: str
    google_credentials_file: str
    admin_ids: set[int]


def get_config() -> Config:
    load_dotenv(BASE_DIR / ".env")

    bot_token = os.getenv("BOT_TOKEN", "").strip()
    google_sheet_url = os.getenv("GOOGLE_SHEET_URL", "").strip()
    google_credentials_file = os.getenv("GOOGLE_CREDENTIALS_FILE", "key.json").strip()
    admin_ids = _parse_admin_ids(os.getenv("ADMIN_IDS", ""))

    if not bot_token:
        raise RuntimeError("BOT_TOKEN is not set in .env")
    if not google_sheet_url:
        raise RuntimeError("GOOGLE_SHEET_URL is not set in .env")

    credentials_path = Path(google_credentials_file)
    if not credentials_path.is_absolute():
        credentials_path = BASE_DIR / credentials_path

    return Config(
        bot_token=bot_token,
        google_sheet_url=google_sheet_url,
        google_credentials_file=str(credentials_path),
        admin_ids=admin_ids,
    )


def _parse_admin_ids(value: str) -> set[int]:
    admin_ids = set()
    for item in value.split(","):
        item = item.strip()
        if not item:
            continue
        try:
            admin_ids.add(int(item))
        except ValueError as exc:
            raise RuntimeError("ADMIN_IDS must contain Telegram IDs separated by commas") from exc
    return admin_ids
