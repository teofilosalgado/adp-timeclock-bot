import logging
import sys
from functools import lru_cache

from adp_timeclock_bot.model import Settings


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


@lru_cache
def get_settings():
    return Settings()  # type: ignore
