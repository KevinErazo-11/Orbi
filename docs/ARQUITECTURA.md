# Arquitectura de Orbi

## Objetivo

Agente local diseñado para **Ubuntu con 8 GB de RAM**, sin API de pago y con acceso mínimo al sistema de archivos. El motor LangGraph es independiente de las tres interfaces.

```mermaid
flowchart TD
 U[Usuario / CLI / PySide6] --> R[route]
 R --> C{route_check / Pydantic}
 C -->|inválido, quedan intentos| RR[route_retry]
 RR --> R
 C -->|search| S[search]
 C -->|qa| Q[qa]
 C -->|list/open/move/help| A[action]
 S --> P[RunnableParallel: nombre + contenido; RRF]
 Q --> P
 P --> M[merge: referencias de memoria]
 M --> V{check_results}
 V -->|vacío, quedan intentos| RS[retry_search]
 RS --> S
 RS --> Q
 V -->|resultado o límite| O[respond: archivos o RAG]
 A --> F[Respuesta / SQLite]
 O --> F
```

## Flujo de datos

1. `OrbiService.ask` carga el historial de SQLite y ejecuta `StateGraph` con estado tipado.
2. `route` usa reglas para comandos explícitos, o la cadena LCEL `ChatPromptTemplate | ChatOllama con JSON schema | StrOutputParser | parse_route_json` para consultas ambiguas. JSON estricto mediante `json.loads` y Pydantic, incluidos campos requeridos y restricciones de acciones.
3. `route_check` permite dos reintentos adicionales si la salida no es válida; si se agotan, valida la ruta heurística. Tres destinos efectivos: `search`, `qa`, `action`.
4. `search` y `qa` invocan `RunnableParallel`: búsqueda por nombre y contenido. La cadena fusiona mediante RRF; `merge` aplica referencias de memoria. `check_results` comprueba el resultado; si está vacío, `retry_search` reformula y vuelve a la misma ruta (máximo dos veces).
5. `respond` devuelve rutas y fragmentos o usa la cadena LCEL Q&A basada en evidencia. `action` ejecuta herramientas Python con autorización. Las operaciones de movimiento se proponen y esperan una confirmación separada.
6. `run` guarda historial, referencias y auditoría; la salida JSON incluye `route`, método, intentos, consultas y traza de nodos.

## Componentes

- `config.py`: parámetros, política de no autorizar carpetas por defecto.
- `security.py`: resolución de rutas, política de extensiones, defensa ante symlinks y `..`.
- `files.py`: exploración, búsqueda de nombres, lectura, apertura, propuesta y aprobación de movimientos.
- `parsers.py`: PDF (pypdf), Jupyter (`.ipynb` como JSON), CSV y texto/código.
- `storage.py`: SQLite (mensajes, documentos, vectores, resultados, auditoría, tokens).
- `retrieval.py`: indexador incremental, vectores float32 en BLOB y similitud coseno con numpy.
- `models.py`: selección Qwen3 4B / Qwen3 1.7B, contexto limitado y EmbeddingGemma 2.
- `prompts.py` / `chains.py`: plantillas, few-shot, cadenas LCEL y RunnableParallel.
- `router.py`: clasificación robusta de intenciones y validaciones.
- `graph.py`: grafo principal y sus nodos.
- `app.py`: fachada de uso en consola y ventana.
- `cli.py`: interfaz de comandos.
- `gui.py`: PySide6 con trabajadores QThread y burbuja X11.
- `evaluation.py`: evaluación reproducible y pruebas de seguridad independientes.

## Decisiones de ingeniería para 8 GB de RAM

- Contexto LLM de 2048 tokens y máximo 384 tokens de respuesta.
- `reasoning=False` para evitar prolongar la generación con Qwen3 cuando Ollama respete ese parámetro.
- Modelo de embeddings con `keep_alive=0`, liberando recursos tras cada operación (más lento pero más seguro para memoria).
- Indexación manual e incremental; no escanea toda la unidad automáticamente.
- Textos fragmentados de hasta 1100 caracteres, 24 fragmentos como máximo por archivo.
- SQLite + numpy en vez de un servidor vectorial de alto consumo.
- Fallback léxico para operar sin modelos disponibles.

## Limitaciones deliberadas

- No shell libre, no borrado, no reemplazo de archivos y no ejecución de código proporcionado por los documentos.
- Acceso a archivos solo dentro de las carpetas autorizadas.
- En Wayland se ofrece ventana independiente; no se garantiza burbuja siempre visible.
- No es una arquitectura multiusuario, ni un sistema de seguridad resistente a adversarios locales con acceso concurrente al sistema de archivos.
- El proyecto Plan B de inventarios está descrito en la propuesta académica, pero separado de esta aplicación.

La imagen `arquitectura_propuesta.png` es histórica: menciona Chroma, que no se usa, y no muestra los ciclos añadidos. El diagrama Mermaid y el paper describen el código 0.2.0.
