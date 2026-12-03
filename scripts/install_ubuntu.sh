#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if command -v python3.13 >/dev/null; then
    PYTHON="${PYTHON:-python3.13}"
else
    PYTHON="${PYTHON:-python3}"
fi

command -v "$PYTHON" >/dev/null || {
    echo "No se encontró Python: $PYTHON"
    exit 1
}

"$PYTHON" -c 'import sys; assert (3, 10) <= sys.version_info[:2] <= (3, 13), "Utiliza Python 3.10-3.13"'

"$PYTHON" -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[desktop,dev]'

echo
echo 'Instalación de Orbi completada.'
echo 'Activa el entorno: source .venv/bin/activate'
echo 'Comprueba Ollama: ollama list'
echo 'Modelo principal: ollama pull qwen3:1.7b'
echo 'Modelo alternativo: ollama pull qwen3:4b'
echo 'Embeddings: ollama pull embeddinggemma-2:270m'
echo 'Diagnóstico: orbi doctor'
