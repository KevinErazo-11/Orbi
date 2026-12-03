#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# No se permite omitir suites si faltan dependencias de integración.
python -c 'import langgraph, langchain_core, langchain_ollama, pypdf; print("Dependencias de integración: OK")'
pytest -q -s | tee eval/full_tests.txt
python eval/debug_failure.py > eval/debug_trace_console.txt
ollama list
python eval/run_experiments.py --model "${1:-qwen3:1.7b}"
if command -v pdflatex >/dev/null; then
  (cd report && pdflatex -interaction=nonstopmode -halt-on-error main.tex && pdflatex -interaction=nonstopmode -halt-on-error main.tex)
else
  echo 'Sube report/main.tex, results_tables.tex, results_figure.tex y debug_trace.tex a Overleaf.'
fi
