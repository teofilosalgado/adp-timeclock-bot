import logging
import sys
from datetime import date
from functools import lru_cache
from pathlib import Path

from ics import Event

from adp_timeclock_bot.constant import ASSETS_FOLDER_PATH, NOW, TIMEZONE
from adp_timeclock_bot.model import Settings


@lru_cache
def get_settings():
    return Settings()  # type: ignore


def get_logger(name: str = "app", level: int = logging.DEBUG) -> logging.Logger:
    """Retorna um logger configurado para escrever apenas no terminal."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Evita adicionar múltiplos handlers se o logger já existir
    if not logger.handlers:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)

        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    # Impede a duplicação de logs pelo logger raiz (root)
    logger.propagate = False
    return logger


def get_calendar_file_path() -> Path:
    """Resolve o caminho do arquivo .ics correspondente ao ano da data atual."""

    calendar_file_path = ASSETS_FOLDER_PATH / f"{NOW.year}.ics"

    if not calendar_file_path.is_file():
        raise FileNotFoundError(
            f"Arquivo de feriados não encontrado para {NOW.year}: {calendar_file_path}"
        )
    return calendar_file_path


def get_event_date(event: Event) -> date:
    """Extrai a data do evento sem deslocar feriados de dia inteiro (VALUE=DATE)."""
    if event.all_day:
        return event.begin.date()

    return event.begin.to(str(TIMEZONE)).date()
