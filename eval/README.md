# Evaluación reproducible

`test_cases.json` contiene 18 entradas fijas: search, qa, list, open, move y help; incluye ausencia de resultados, bloqueo de rutas y propuesta de movimiento. `examples/eval_cases.json` conserva las 30 consultas de recuperación originales.

Con Ollama activo y los modelos instalados:

```bash
python eval/run_experiments.py --model qwen3:1.7b
```

E1: 3 configuraciones × 18 consultas × 3 repeticiones, mismo prompt few-shot, clasificación directa sin reglas ni fallback. E2: 3 estrategias × 18 × 3, configuración determinista fija. CoT se implementa como instrucciones explícitas por pasos, sin habilitar thinking de Qwen3 ni solicitar su razonamiento privado. E3: 18 casos × 2 diseños (mismo grafo, reintentos 0 vs. 2), mismo índice, sesiones aisladas. El benchmark de apertura usa el comportamiento sin sesión gráfica; la prueba visual debe hacerse manualmente. La puntuación Q&A usa archivo correcto, palabra clave y fuentes (proxy, no garantía de calidad factual); revisar las respuestas manualmente. Los casos de movimiento solo generan una propuesta o prueban bloqueo; las pruebas de aprobación trabajan con archivos temporales.

El script guarda filas, tiempos, errores, trazas, llamadas LLM y criterios. `--only E1` (o E2/E3) permite ejecutar un experimento individual en otro archivo con `--output`. Solo una corrida completa genera `report/results_tables.tex`; recompilar el paper después y discutir los resultados reales, incluyendo fallos. Exactitud = aciertos/total. Consistencia = proporción de casos con las tres predicciones válidas e idénticas. Las latencias incluyen invocación y validación (carga en frío incluida); E3 excluye indexación. Llamadas LLM cuentan intentos de generación/clasificación, no embeddings. No se generan valores de ejemplo como si fueran medidos.

**Evidencia de depuración:** `pytest -q -s tests/test_r7_r9_graph.py` produce trazas reales con respuestas inválidas y búsqueda vacía inyectadas de forma controlada. Guardar salida con `tee eval/debug_trace.txt` y explicar el fallo (JSON truncado, o resultado vacío), la corrección (arista de retorno) y el resultado. No confundir estas pruebas con latencia de Ollama.

`python eval/debug_failure.py` ejecuta fallos controlados con el grafo real y guarda `eval/debug_trace.json` y `report/debug_trace.tex`. La figura de E3 se crea en `report/results_figure.tex` al completar los experimentos. Para ejecutar la verificación completa y compilar el paper: `bash scripts/verify_submission.sh qwen3:1.7b`.
