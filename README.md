# ADP Timeclock Bot

Bot de automação para registro de ponto eletrônico no portal **ADP Expert Brasil** (`expert.cloud.brasil.adp.com`), com autenticação SSO via **Atos/Siemens WAC** (`wac.das.myatos.net`) utilizando código TOTP.

## O que este projeto faz

O `adp-timeclock-bot` automatiza o fluxo completo de marcação de ponto usando o navegador [Camoufox](https://camoufox.com/) com simulação de interação humana (`humanize=True`), geolocalização configurável e fuso horário `America/Sao_Paulo`:

1. **Verificação de feriados:** Antes de abrir o navegador, consulta o calendário `.ics` correspondente ao ano atual em `assets/` (ex.: `assets/2026.ics`, `assets/2027.ics`). Caso a data atual seja um feriado, a execução é suspensa.
2. **Acesso e redirecionamento:** Acessa a URL configurada e aguarda o redirecionamento para `wac.das.myatos.net`.
3. **Autenticação com TOTP:** Seleciona o método de autenticação via TOTP, preenche `DAS ID`, senha e gera automaticamente o código TOTP de 6 dígitos (SHA-1, janela de 30s).
4. **Marcação de ponto:** Aguarda o carregamento do portal `expert.cloud.brasil.adp.com/expert2/v5/**` e localiza o botão **Bater Ponto**.
   - Em modo `--dry-run` (padrão), o botão **não** é clicado.
   - Em modo `--full-run`, o botão é clicado para efetivar o registro.
5. **Notificações via ntfy (opcional):** Se `ADP_TIMECLOCK_BOT__NTFY_TOPIC` estiver definido, envia notificações push no início do processo, em caso de suspensão por feriado, em caso de erro (com o *traceback*) e ao finalizar (com uma captura de tela em anexo).

## Configuração

1. Crie o arquivo `.env` a partir do modelo `.env.example`:

```bash
cp .env.example .env
```

2. Preencha as variáveis de ambiente no arquivo `.env`:

| Variável                         | Obrigatória | Descrição                                                                               |
| -------------------------------- | ----------- | --------------------------------------------------------------------------------------- |
| `ADP_TIMECLOCK_BOT__URL`         | Sim         | URL inicial de acesso ao portal de ponto (`http://` ou `https://`).                     |
| `ADP_TIMECLOCK_BOT__DAS_ID`      | Sim         | Usuário DAS.                                                                            |
| `ADP_TIMECLOCK_BOT__PASSWORD`    | Sim         | Senha do usuário DAS.                                                                   |
| `ADP_TIMECLOCK_BOT__TOTP_SECRET` | Sim         | Chave TOTP.                                                                             |
| `ADP_TIMECLOCK_BOT__LATITUDE`    | Sim         | Latitude para geolocalização do navegador (`-90.0` a `90.0`).                           |
| `ADP_TIMECLOCK_BOT__LONGITUDE`   | Sim         | Longitude para geolocalização do navegador (`-180.0` a `180.0`).                        |
| `ADP_TIMECLOCK_BOT__NTFY_TOPIC`  | Não         | URL completa do tópico [ntfy](https://ntfy.sh/) para receber notificações e evidências. |

## Opções da linha de comando (CLI)

- `--headless` / `--headed` (`-l`): controla a visibilidade da janela do navegador (padrão: `--headed`).
- `--dry-run` / `--full-run` (`-d`): em `--dry-run` (padrão), o botão de ponto não é pressionado; em `--full-run`, o botão é pressionado.

## Execução

### Local

#### Opção 1: Usando `uv`

1. Instale as dependências do projeto:

```bash
uv sync
```

2. Instale as dependências de sistema do Firefox e baixe o binário do Camoufox:

```bash
uv run playwright install-deps firefox
uv run camoufox fetch
```

3. Execute o bot:

```bash
# Modo padrão (--headed --dry-run): abre o navegador, mas NÃO clica em "Bater Ponto"
uv run adp-timeclock-bot

# Modo headless sem bater o ponto
uv run adp-timeclock-bot --headless --dry-run

# Modo completo (efetua o registro de ponto)
uv run adp-timeclock-bot --full-run

# Modo completo em headless
uv run adp-timeclock-bot --headless --full-run
```

Para consultar todas as opções da CLI:

```bash
uv run adp-timeclock-bot --help
```

#### Opção 2: Usando Podman (`run.sh`)

O script `run.sh` constrói a imagem `adp-timeclock-bot:latest` a partir do `Dockerfile` e executa o container carregando o arquivo `.env`:

```bash
# Executa em modo seguro padrão (--headless --dry-run)
./run.sh

# Executa batendo o ponto de fato
./run.sh --headless --full-run
```

> **Dica:** Caso enfrente limites de taxa da API do GitHub ao baixar o Camoufox durante o build da imagem, exporte a variável `GITHUB_TOKEN` antes de rodar `./run.sh`.

