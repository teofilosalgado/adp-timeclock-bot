# syntax=docker/dockerfile:1

FROM python:3.14-slim-bookworm

# Instala o gerenciador uv a partir da imagem oficial
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Cria usuário não-root com HOME gravável (exigido pelo Camoufox para ~/.camoufox e ~/.cache)
RUN groupadd --gid 1000 appuser \
    && useradd --uid 1000 --gid appuser --create-home --shell /bin/bash appuser \
    && mkdir -p /home/appuser/.camoufox /home/appuser/.cache \
    && chown -R appuser:appuser /app /home/appuser

# 1) Instala dependências Python primeiro para aproveitar o cache de camadas do Docker
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# 2) Instala dependências nativas de sistema necessárias para o Firefox/Camoufox
RUN uv run --no-sync playwright install-deps firefox \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# 3) Copia o código-fonte e instala o pacote do projeto
COPY README.md ./
COPY src/ ./src/
COPY assets/ ./assets/
RUN uv sync --frozen --no-dev \
    && chown -R appuser:appuser /app

# 4) Pré-baixa o binário do Camoufox e o modelo fpgen no cache do appuser
#    (evita downloads em runtime e cold starts longos no Cloud Run Jobs)
USER appuser
ENV HOME=/home/appuser

RUN --mount=type=secret,id=github_token,uid=1000,gid=1000,mode=0400,required=false \
    if [ -f /run/secrets/github_token ]; then \
        export GITHUB_TOKEN="$(cat /run/secrets/github_token)"; \
    fi \
    && uv run --no-sync camoufox fetch \
    && uv run --no-sync python -c "import fpgen; fpgen.generate()"

# Todas as variáveis do .env são injetadas em runtime pelo Cloud Run Jobs via Secret Manager
ENTRYPOINT ["adp-timeclock-bot"]
CMD ["--headless", "--full-run"]
