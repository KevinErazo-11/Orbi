# Changelog

## 0.2.0 — Correcciones y rúbrica

- Qwen3 `reasoning=False` en todos los clientes de generación, parámetros R11 por nodo.
- R7: dos ciclos explícitos, validación del router y recuperación vacía; máximo dos reintentos por ciclo.
- R9: JSON estricto y Pydantic en todas las rutas; `orbi ask --json` y auditoría.
- R1–R4: plantillas, few-shot, LCEL y RunnableParallel utilizados por el grafo.
- Evaluador E1–E3, 18 casos con las seis intenciones, pruebas de fallos controlados y paper IEEE.
- Pendiente de ejecutar las integraciones y los experimentos con Ollama en el equipo de entrega.

## 0.1.0 — Primera entrega académica

- Grafo LangGraph con enrutamiento, búsqueda paralela y unión RRF.
- Modelos Ollama Qwen3 4B / Qwen3 1.7B y EmbeddingGemma 2.
- Indexación incremental y búsqueda léxica offline.
- Lectura de PDF, Jupyter, CSV, código y documentos de texto.
- Memoria SQLite y referencias a archivos entre mensajes.
- Herramientas locales con carpetas permitidas y aprobaciones de movimiento.
- CLI, ventana PySide6 y burbuja X11 opcional.
- 30 ejemplos etiquetados, pruebas de seguridad y evaluación reproducible.
