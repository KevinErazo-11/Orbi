# Matriz de cumplimiento — rúbrica del profesor

**Versión:** 0.2.0.
**Entorno validado:** Ubuntu 26.04 LTS, Python 3.13,
CPU y Ollama 0.40.16.

Se ejecutaron 55 pruebas automatizadas, experimentos
E1–E3 con modelos locales y pruebas funcionales de CLI y GUI.
La instalación completa desde cero con el instalador
actualizado todavía requiere validación independiente.

| ID | Evidencia concreta | Estado |
|---|---|---|
| R1 | `prompts.py`: router few-shot, Q&A y reformulación; variantes zero-shot y CoT. | Validado |
| R2 | Tres ejemplos JSON en EXAMPLES y comparación experimental zero/few/CoT. | Validado |
| R3 | `chains.py`: composición LCEL prompt, modelo y parser. | Validado |
| R4 | RunnableParallel con búsqueda por nombre y contenido, fusionadas mediante RRF. | Validado |
| R5 | Enrutamiento condicional con tres destinos efectivos y seis intenciones. | Validado |
| R6 | Historial SQLite y referencias ordinales entre consultas. | Validado en CLI y GUI |
| R7 | AgentState TypedDict, 10 nodos, aristas condicionales y dos ciclos de recuperación acotados. | Validado mediante pruebas y trazas |
| R8 | Herramientas reales de búsqueda, lectura, listado, apertura y movimiento. | Validado |
| R9 | RouteSchema, Pydantic, parser JSON y recuperación ante salidas inválidas. | Validado mediante pruebas y trazas |
| R10 | Ollama local, qwen3:1.7b, qwen3:4b y embeddinggemma-2:270m. | Validado |
| R11 | NODE_PARAMETERS y comparación de temperature, top-p y top-k en E1. | Evaluado experimentalmente |
| R12 | RAG con referencias y movimiento protegido mediante autorización humana. | Validado en CLI y GUI |
| R13 | CLI interactiva y aplicación PySide6. Burbuja opcional X11. | CLI y GUI validadas; burbuja X11 pendiente |

## Evidencias reproducibles

- `eval/full_tests.txt`: 55 pruebas automatizadas superadas
  antes de los ajustes finales de instalación.
- `eval/results.json`: resultados experimentales E1–E3.
- `eval/debug_trace.json`: traza de fallos controlados.
- `eval/debug_trace_console.txt`: salida de depuración.
- `eval/test_cases.json`: 18 casos experimentales etiquetados.
- `report/main.tex`: informe científico IEEE.
- `report/main.pdf`: informe compilado.

## Resultados experimentales

| Experimento | Configuración | Exactitud o éxito |
|---|---|---:|
| E1 | Determinista | 77.78 % |
| E1 | Balanceada | 75.93 % |
| E1 | Creativa | 79.63 % |
| E2 | Zero-shot | 77.78 % |
| E2 | Few-shot | 77.78 % |
| E2 | Chain-of-Thought | 83.33 % |
| E3 | Primer diseño | 83.33 % |
| E3 | Segundo diseño | 83.33 % |

E1 y E2 utilizan tres repeticiones por caso y condición.
E3 compara ambos diseños sobre 18 casos.

## Observaciones técnicas y limitaciones

- Qwen3 utiliza reasoning=False para evitar el modo thinking
  interno durante el enrutamiento.
- El router utiliza temperature=0, top_p=0.9 y top_k=20.
- La configuración determinista no obtuvo la mayor exactitud
  en E1, pero presentó mayor consistencia.
- CoT obtuvo la mayor exactitud en E2; few-shot presentó
  menor latencia promedio.
- E3 obtuvo el mismo éxito en ambos diseños. Los reintentos
  no se activaron en esa evaluación, por lo que no puede
  atribuirse una mejora causal a los ciclos de recuperación.
- Los fallos controlados de depuración utilizan respuestas
  simuladas para provocar errores reproducibles.
- R7 permite dos reintentos adicionales por ciclo y termina
  mediante fallback o abstención.
- R9 valida intent, query, target y destination mediante
  un esquema estricto. Esto no sustituye los permisos.
- Se observaron resultados irrelevantes ante algunas
  consultas y errores de clasificación de intenciones.
- La búsqueda semántica recuperó el notebook federado en
  primera posición; la búsqueda offline, en segunda.
  Esta comparación corresponde a una sola consulta.
- La GUI bloqueó el acceso a /etc/passwd y realizó un
  movimiento únicamente después de la autorización.
- El archivo de demostración movido fue restaurado.
- La indexación incremental reconoció 18 archivos sin
  cambios y cero errores.
- En Wayland se utiliza la ventana independiente.
  La burbuja arrastrable requiere X11 y no se ha probado.
- Se produjo una incidencia de entrada de teclado en una
  terminal durante la demo offline. Su causa no se confirmó.
  La demostración semántica posterior funcionó normalmente.

## Entregables del profesor

- Código y README: actualizados, pendientes de revisión final.
- Inicio rápido: cinco comandos con entorno previamente activo.
- Paper IEEE: corregido con resultados reales y compilado.
- Experimentos E1–E3: ejecutados y respaldados.
- Depuración: trazas controladas generadas.
- CLI y GUI: pruebas funcionales realizadas.
- Video de 3–5 minutos: grabación pendiente.
- Defensa oral de 10 minutos: preparación pendiente.
- Registro de IA: apéndice del paper y docs/AI_USAGE_LOG.md;
  pendiente de revisión final.
- Repositorio: pendiente de inspección final y limpieza.
