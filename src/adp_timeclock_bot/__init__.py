import click
import requests

from .main import run
from .util import get_logger, get_settings

logger = get_logger(__name__)


@click.command()
@click.option(
    "--headless/--headed",
    "-l",
    help="Control browser window visibility.",
    is_flag=True,
    default=False,
)
@click.option(
    "--dry-run/--full-run",
    "-d",
    help="dry-run: The punch button will not be pressed.\nfull-run: The punch button *will* be pressed.",
    is_flag=True,
    default=True,
)
def main(headless: bool, dry_run: bool) -> None:
    logger.info("Processo iniciado.")
    logger.info("Parâmetros:")
    logger.info("  headless: %s", headless)
    logger.info("  dry_run: %s", dry_run)

    ntfy_topic = get_settings().ntfy_topic
    if ntfy_topic:
        requests.post(
            ntfy_topic,
            data="Em instantes, evidências da marcação de ponto serão enviadas para seu celular.",
            headers={
                "Title": "Processo Iniciado",
                "Tags": "yellow_circle",
            },
        )

    run(headless, dry_run)
    logger.info("Processo finalizado.")
