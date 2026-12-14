import hashlib
import os
import tempfile
import time
import traceback
from urllib.parse import urlparse

import pyotp
import requests
from camoufox.sync_api import Camoufox
from ics import Calendar, Event

from adp_timeclock_bot.constant import NOW
from adp_timeclock_bot.util import (
    get_calendar_file_path,
    get_event_date,
    get_logger,
    get_settings,
)

logger = get_logger(__name__)
TIMEOUT = 60_000

USERNAME_SELECTOR = (
    'input[name="com.siemens.dxa.applications.web.authn.challenging.username"]'
)
PASSWORD_SELECTOR = (
    'input[name="com.siemens.dxa.applications.web.authn.challenging.response"]'
)
TOTP_SELECTOR = (
    'input[name="com.siemens.dxa.applications.web.authn.challenging.response2"]'
)
TOTP_METHOD_BUTTON = 'button[form="formTotp"]'
PUNCH_BUTTON_SELECTOR = (
    '[aria-label="Bater Ponto"] input[type="submit"][value="Login"], '
    '[data-testid="btn_punch_gadget-punch-in"], '
    '[aria-label="Bater Ponto"]'
)


def is_holiday() -> Event | None:
    calendar_file_content = get_calendar_file_path().read_text(encoding="utf-8")
    calendar = Calendar(calendar_file_content)
    event = next(
        iter(event for event in calendar.events if get_event_date(event) == NOW), None
    )
    return event


def _generate_totp(secret: str, min_remaining_seconds: int = 4) -> str:
    """Generate a 6-digit SHA1 TOTP code, waiting if the current window is about to expire."""
    totp = pyotp.TOTP(secret, digits=6, digest=hashlib.sha1, interval=30)  # type: ignore
    remaining = totp.interval - (time.time() % totp.interval)
    if remaining < min_remaining_seconds:
        wait_time = remaining + 0.5
        # logger.info("Aguardando %.1fs pela próxima janela TOTP...", wait_time)
        time.sleep(wait_time)
    return totp.now()


def run(headless: bool, dry_run: bool) -> None:
    """Execute the ADP timeclock flow using Camoufox."""
    try:
        camoufox_config = {
            "geolocation:latitude": get_settings().latitude,
            "geolocation:longitude": get_settings().longitude,
            "timezone": "America/Sao_Paulo",
        }

        logger.info("Etapa 0: Checando se hoje é feriado...")
        event = is_holiday()
        if event is not None:
            logger.info("Etapa 0: Hoje é feriado, execução suspendida.")
            ntfy_topic = get_settings().ntfy_topic
            if ntfy_topic:
                requests.post(
                    ntfy_topic,
                    data=f"Hoje, {NOW.strftime('%d/%m/%Y')} é feriado em Londrina, PR: {event.name}.",
                    headers={
                        "Title": "Processo Suspendido",
                        "Tags": "white_circle",
                    },
                )
            return
        logger.info("Etapa 0: Hoje não é feriado :( .")

        with Camoufox(
            humanize=True,
            headless=headless,
            locale="pt-BR",
            i_know_what_im_doing=True,
            config=camoufox_config,
        ) as browser:
            page = browser.new_page()
            page.set_default_timeout(TIMEOUT)

            # Etapa 1: Acessar estritamente a URL inicial
            logger.info("Etapa 1: Acessando %s...", get_settings().url)
            page.goto(get_settings().url, wait_until="domcontentloaded")
            logger.info("Etapa 1: Acessado com sucesso.")

            # Etapa 2: Aceitar redirecionamento automático para wac.das.myatos.net
            logger.info(
                "Etapa 2: Aguardando redirecionamento para wac.das.myatos.net..."
            )
            page.wait_for_url(
                lambda url: urlparse(url).hostname == "wac.das.myatos.net",
                timeout=TIMEOUT,
            )
            logger.info("Etapa 2: Redirecionado com sucesso.")

            # Etapa 3: Clicar no botão <button form="formTotp"> e aguardar página de login
            logger.info("Etapa 3: Selecionando método de autenticação TOTP...")
            totp_btn = page.locator(TOTP_METHOD_BUTTON)
            totp_btn.wait_for(state="visible")
            totp_btn.click()
            page.wait_for_url("**/portal/auth.jsp*", timeout=TIMEOUT)
            logger.info("Etapa 3: Método selecionado com sucesso.")

            # Etapa 4: Preencher DAS ID, Password e AUTH Code (TOTP)
            logger.info("Etapa 4: Preenchendo credenciais e TOTP...")
            username_input = page.locator(USERNAME_SELECTOR)
            username_input.wait_for(state="visible")
            username_input.fill(get_settings().username)

            page.locator(PASSWORD_SELECTOR).fill(get_settings().password)

            code = _generate_totp(get_settings().totp_secret)
            totp_input = page.locator(TOTP_SELECTOR)
            totp_input.fill(code)
            totp_input.press("Enter")
            logger.info("Etapa 4: Credenciais preenchidas.")

            # Etapa 5: Aceitar redirecionamento para a página principal do sistema de ponto
            logger.info(
                "Etapa 5: Aguardando redirecionamento para expert.cloud.brasil.adp.com..."
            )
            page.wait_for_url(
                "**/expert.cloud.brasil.adp.com/expert2/v5/**",
                timeout=TIMEOUT,
            )
            page.wait_for_load_state("networkidle", timeout=TIMEOUT)
            logger.info("Etapa 5: Redirecionado com sucesso.")

            # Etapa 6: Localizar botão de Bater Ponto
            punch_button = page.locator(PUNCH_BUTTON_SELECTOR).first
            punch_button.wait_for(state="visible", timeout=TIMEOUT)

            if not dry_run:
                logger.info("Etapa 6: Clicando em 'Bater Ponto'...")
                punch_button.click()
                page.wait_for_load_state("networkidle", timeout=TIMEOUT)
                time.sleep(5)
                logger.info("Etapa 6: Ponto batido com sucesso.")

            ntfy_topic = get_settings().ntfy_topic
            if ntfy_topic:
                with tempfile.TemporaryDirectory() as tmp_dir:
                    screenshot_file_path = os.path.join(tmp_dir, "screenshot.png")
                    page.screenshot(path=screenshot_file_path, full_page=True)
                    with open(screenshot_file_path, "rb") as screenshot_file:
                        requests.put(
                            ntfy_topic,
                            data=screenshot_file,
                            params={
                                "title": "Processo Finalizado com Sucesso",
                                "message": "Evidência em anexo.",
                                "filename": "screenshot.png",
                                "tags": "green_circle",
                            },
                        )
    except Exception as e:
        logger.exception("Erro ao Executar Processo:")
        ntfy_topic = get_settings().ntfy_topic
        if ntfy_topic:
            requests.post(
                ntfy_topic,
                data=f"{type(e).__name__}: {traceback.format_exc()}",
                headers={
                    "Title": "Erro ao Executar Processo",
                    "Tags": "red_circle",
                },
            )
