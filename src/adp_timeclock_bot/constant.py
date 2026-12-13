from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ASSETS_FOLDER_PATH = Path(__file__).resolve().parents[2] / "assets"
TIMEZONE = ZoneInfo("America/Sao_Paulo")
NOW = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
