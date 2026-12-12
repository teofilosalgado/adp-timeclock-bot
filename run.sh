#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="adp-timeclock-bot:latest"
ENV_FILE=".env"

if [[ ! -f "$ENV_FILE" ]]; then
    echo "Erro: arquivo '$ENV_FILE' não encontrado." >&2
    exit 1
fi

BUILD_ARGS=()
if [[ -n "${GITHUB_TOKEN:-}" ]]; then
    BUILD_ARGS+=(--secret "id=github_token,env=GITHUB_TOKEN")
fi

echo "Construindo imagem '$IMAGE_NAME' com Podman..."
podman build "${BUILD_ARGS[@]}" -t "$IMAGE_NAME" .

# Por padrão executa em modo seguro (--headless --dry-run) caso nenhum argumento seja passado
RUN_ARGS=("$@")
if [[ ${#RUN_ARGS[@]} -eq 0 ]]; then
    RUN_ARGS=(--headless --dry-run)
fi

echo "Executando container '$IMAGE_NAME' (${RUN_ARGS[*]})..."
podman run --rm \
    --env-file "$ENV_FILE" \
    --shm-size=1g \
    "$IMAGE_NAME" "${RUN_ARGS[@]}"
