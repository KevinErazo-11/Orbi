#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Entorno aislado de la configuración habitual.
export XDG_CONFIG_HOME="$PWD/.demo_state/config"
export XDG_DATA_HOME="$PWD/.demo_state/data"

# Modelos utilizados en la validación experimental.
orbi config model qwen3:1.7b
orbi config fallback qwen3:4b
orbi config embedding embeddinggemma-2:270m

if [[ "${1:-}" == "--offline" ]]; then
    mode=(--offline)
else
    mode=()
fi

orbi config add-root "$PWD/examples/demo_files"
orbi index "${mode[@]}"
orbi chat "${mode[@]}"
