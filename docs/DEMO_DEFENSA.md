# Video (3–5 minutos) y defensa (10 minutos)

Grabar en Ubuntu con el entorno activo y `orbi doctor` sin errores. Usar una carpeta de demostración, no archivos personales. El video debe mostrar la ejecución real, no diapositivas simuladas.

| Tiempo | Qué demostrar |
|---|---|
| 0:00–0:25 | Problema, modelos locales y diagrama; `orbi doctor`. |
| 0:25–1:00 | Search: `orbi ask --json "Busca el notebook de aprendizaje federado"`; mostrar rutas y JSON. |
| 1:00–1:40 | QA: `orbi ask "¿Qué dice el primero?"`; memoria y fuentes. Usar misma sesión. |
| 1:40–2:20 | Action: `orbi ask "Lista los archivos"`, `orbi ask "Abre el primero"`, `orbi ask "ayuda"`. |
| 2:20–3:00 | Acción move con archivos sintéticos: `orbi ask "Mueve RUTA_ORIGEN -> RUTA_DESTINO"`, mostrar propuesta, no mover hasta confirmar. |
| 3:00–3:40 | R7: `orbi ask --offline --json "Busca zzzxyzzxqv"`; mostrar `search_retries` y traza; test `pytest -q -s tests/test_r7_r9_graph.py::test_json_retry_recovers` para JSON inválido controlado. |
| 3:40–4:20 | R9: explicar campos JSON, E1–E3 medidos y ausencia de cambios sin aprobación. |

Defensa: 1 min objetivo, 2 min arquitectura/estado, 3 min demo, 2 min experimentos y fallos, 2 min preguntas/cambio en vivo. Ensayar cambiar `NODE_PARAMETERS['route']['temperature']`, límite de reintentos o modelo `orbi config model qwen3:1.7b`. Explicar por qué no se ejecuta `move` a partir de una salida libre del LLM.

Preguntas: ¿qué diferencia hay entre un retry y fallback? ¿Dónde se ejecuta RunnableParallel? ¿Cómo se valida JSON? ¿Por qué RAG no es entrenamiento? ¿Qué limitación tiene la métrica QA? ¿Cómo se cuentan las llamadas LLM? ¿Qué garantiza Python frente a Qwen? ¿Qué datos persisten entre turnos? Revisar `docs/CUMPLIMIENTO.md`.
