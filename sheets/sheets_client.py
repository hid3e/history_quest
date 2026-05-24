import gspread
from gspread.exceptions import NoValidUrlKeyFound
from google.oauth2.service_account import Credentials

from history_bot.config import Config


SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def get_spreadsheet(config: Config):
    credentials = Credentials.from_service_account_file(
        config.google_credentials_file,
        scopes=SCOPES,
    )
    client = gspread.authorize(credentials)

    sheet_url_or_id = config.google_sheet_url.strip()
    try:
        if sheet_url_or_id.startswith(("http://", "https://")):
            return client.open_by_url(sheet_url_or_id)
        return client.open_by_key(sheet_url_or_id)
    except NoValidUrlKeyFound as exc:
        raise RuntimeError(
            "GOOGLE_SHEET_URL must be a full Google Sheets URL "
            "like https://docs.google.com/spreadsheets/d/<spreadsheet_id>/edit "
            "or just the spreadsheet ID."
        ) from exc
