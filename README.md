# 🪐 ORBI — Asistente inteligente local para Ubuntu

**Kevin Erazo · Steven Rodríguez**  
**Proyecto final — Agentes Inteligentes (LangChain + LangGraph + Ollama)**

Orbi busca archivos por nombre **y por contenido**, responde preguntas sobre documentos, recuerda referencias entre mensajes y puede abrir o proponer mover archivos con autorización. Funciona localmente: no requiere cuentas ni API de pago. Ofrece tres interfaces: **consola**, **aplicación PySide6** y **burbuja opcional en X11**.

> **Versión 0.2.0 — validada en Ubuntu.** Se superaron 55 pruebas automatizadas y se completaron los experimentos E1–E3 con modelos locales reales. Se verificaron la CLI, la GUI, RAG, memoria conversacional, seguridad y autorización humana de movimientos. La burbuja flotante requiere X11 y no se verificó en esa sesión gráfica.

## Inicio rápido (5 comandos, desde la raíz del ZIP extraído)

Requisitos previos: Ubuntu, Python 3.10–3.13, Ollama reciente instalado y servicio activo (`ollama list` debe funcionar). En el entorno Conda/venv activo:

```bash
python -m pip install -e '.[desktop,dev]'
ollama pull qwen3:1.7b
ollama pull qwen3:4b
ollama pull embeddinggemma-2:270m
bash scripts/run_demo.sh
```

El script usa configuración y datos de prueba aislados en `.demo_state` y abre la CLI. Para el escritorio, instalar `python -m pip install -e '.[desktop,dev]'` y ejecutar `orbi gui` con tus carpetas autorizadas. Para actualizar tu entorno existente, reinstala en modo editable desde este nuevo directorio, sin borrar tu configuración.

### Verificación R7/R9 y experimentos

```bash
orbi ask --json "Poisson"
orbi ask --offline --json "Busca zzzxyzzxqv"
pytest -q -s tests/test_r7_r9_graph.py
python eval/run_experiments.py --model qwen3:1.7b --embedding embeddinggemma-2:270m --repetitions 3 --only all --output eval/results.json
```

`route` es el JSON validado, `routing_method` indica reglas/LLM/fallback, `trace` muestra nodos, `router_attempts` cuenta intentos de clasificación, `search_retries` y `queries` muestran reintentos. Las consultas explícitas usan reglas y no llaman al LLM. El máximo es de 2 reintentos adicionales por tipo de fallo. E1–E3 generan JSON y tablas LaTeX reales; ver `eval/README.md` y `report/main.tex`. El paper se entrega en IEEEtran de dos columnas, con apéndice de uso de IA. La grabación debe realizarse en el equipo del grupo (`docs/DEMO_DEFENSA.md`).

## 1. Requisitos

- Ubuntu 22.04/24.04/26.04 u otra distribución Linux equivalente, Python **3.10–3.13**.
- **8 GB de RAM física**: los modelos más grandes pueden quedarse sin memoria. Orbi está configurado con contexto de 2048 tokens y modelos moderados.
- Ollama instalado y arrancado (`systemctl status ollama`).
- Internet **solo para instalar dependencias y descargar los modelos**. Las consultas y documentos permanecen locales.

| Función | Modelo Ollama | Tamaño en disco orientativo |
|---|---|---:|
| Motor principal validado | `qwen3:1.7b` | ~1.4 GB |
| Modelo alternativo | `qwen3:4b` | ~2.5 GB |
| Embeddings | `embeddinggemma-2:270m` | Consultar ollama list |

> **Nota:** no es necesario descargar ambos modelos conversacionales. Si solo instalas `qwen3:1.7b`, Orbi lo selecciona como alternativa automáticamente. El programa también puede buscar nombres y contenido por coincidencia léxica sin Ollama.

## 2. Instalación desde el ZIP (VS Code + terminal Ubuntu)

```bash
unzip Orbi_Corregido.zip
cd Orbi
bash scripts/install_ubuntu.sh
source .venv/bin/activate
```

El script crea `.venv` e instala el paquete con las dependencias de interfaz. Si ya trabajas con tu entorno Conda `(vision)`, puedes utilizarlo en lugar de `.venv`:

```bash
conda activate vision
pip install -e '.[desktop]'
```

En **otra terminal** o con Ollama activo:

```bash
ollama pull qwen3:4b
ollama pull embeddinggemma-2:270m
# Si tu equipo se queda sin RAM o va demasiado lento:
# ollama pull qwen3:1.7b
```

Comprueba la instalación:

```bash
orbi doctor
```

Orbi **no autoriza ninguna carpeta por defecto**. Para una demo sin tocar tus documentos personales:

```bash
orbi config add-root "$PWD/examples/demo_files"
orbi index               # búsqueda semántica; puede tardar en CPU
orbi ask "Busca el documento donde se explica Poisson"
orbi ask "¿Qué dice el material de Poisson?"
orbi ask "abre el primero"
```

Para probar sin cargar modelos (más rápido, con búsqueda léxica):

```bash
orbi index --offline
orbi ask --offline "Busca el notebook de aprendizaje federado"
```

Para autorizar una carpeta real tuya:

```bash
orbi config add-root "$HOME/Documents/SEMESTRE 8"
# Usa la ruta REAL existente; si no existe, el comando no la autoriza.
orbi index
```

## 3. Tres interfaces

**Consola interactiva:**

```bash
orbi chat
```

**Aplicación de escritorio:**

```bash
orbi gui
```

**Burbuja flotante en X11:**

```bash
orbi gui --bubble
```

- En X11 la burbuja se puede mover arrastrándola y abrir la ventana haciendo clic.
- En Wayland, por restricciones del compositor, Orbi utiliza una **ventana tradicional** y desactiva la burbuja (sin afectar al motor ni a las herramientas).
- Desde la ventana gráfica: **+ Carpeta** permite autorizar rutas; **Indexar** crea el índice; **Autorizar movimiento** solicita el código generado por la vista previa.
- La GUI ejecuta las consultas e indexaciones en hilos de trabajo para no bloquear la ventana; el modelo puede seguir tardando en CPU.

## 4. ¿Qué le puedes pedir?

```bash
orbi ask "Encuentra el notebook donde hicimos FedAvg"
orbi ask "Busca las notas sobre el teorema de Bayes"
orbi ask "¿Qué contiene el archivo de procesamiento de Fourier?"
orbi ask "Abre el segundo"
orbi list
orbi history
```

**Movimiento protegido de archivos:**

```bash
orbi propose-move "/ruta/autorizada/origen.pdf" "/ruta/autorizada/destino.pdf"
# NO hay cambios todavía. Revisa las dos rutas indicadas.
orbi approve CODIGO_DE_12_CARACTERES
```

También puedes escribir `Mueve /ruta/autorizada/origen.pdf -> /ruta/autorizada/destino.pdf` en el chat. Orbi crea una **propuesta** y exige una aprobación explícita de un solo uso con caducidad de 10 minutos. No sobrescribe archivos, no borra, no ejecuta scripts ni comandos arbitrarios, y no permite movimientos fuera de las carpetas autorizadas. Los traslados se limitan por seguridad a archivos de la misma partición.

## 5. Evaluación reproducible (30 consultas)

```bash
orbi evaluate
```

Por defecto, la evaluación es **offline** y utiliza los 18 archivos sintéticos de `examples/demo_files` con 30 consultas etiquetadas en `examples/eval_cases.json`. Mide:

- Recuperación **top-3** del buscador combinado (nombre + contenido).
- Recuperación top-3 de una búsqueda de **solo nombres** (línea base).
- Exactitud del **enrutamiento**.
- Mediana de tiempo por consulta.
- Cinco verificaciones independientes de autorización y seguridad en una carpeta temporal.

Genera un informe JSON dentro de `~/.local/share/orbi/`. Para medir tu configuración real (requiere los modelos descargados):

```bash
orbi evaluate --live
```

> Los resultados del benchmark sintético no representan una garantía de rendimiento en documentos reales. En especial, `--live` en CPU puede tener tiempos de respuesta considerablemente mayores que el modo offline. No deben presentarse como mediciones reales sobre tu computador sin ejecutarlo allí.

## 6. Configuración

```bash
orbi config show
orbi config add-root "/home/paul/Documents/SEMESTRE 8"
orbi config remove-root "/ruta/ya/no/autorizada"
orbi config model qwen3:1.7b
orbi config fallback qwen3:4b
orbi config embedding embeddinggemma-2:270m
orbi doctor
```

**Archivos locales de Orbi:**

- `~/.config/orbi/config.json`: preferencias y carpetas autorizadas.
- `~/.local/share/orbi/orbi.db`: memoria conversacional, índice y auditoría SQLite.
- `~/.local/share/orbi/evaluation_*.json`: resultados de evaluación.

El índice solo procesa archivos de extensiones permitidas (`.pdf`, `.ipynb`, `.md`, `.txt`, `.csv`, `.py`, `.json`, `.tex`, etc.). Los PDFs escaneados requieren OCR, **no incorporado** en esta versión. Los archivos mayores de 2 MB se omiten para limitar la carga. Los embeddings se guardan localmente y se actualizan cuando cambian los archivos.

## 7. Cómo funciona (requisitos del curso)

| Requisito | Implementación |
|---|---|
| Ingeniería de prompts | Instrucciones separadas para clasificación y respuestas con evidencia; documentos como datos no confiables |
| Enrutamiento | Nodo LangGraph `route` → `search`, `qa`, `list`, `open`, `move`, `help`; reglas y salida estructurada con Qwen cuando es necesario |
| Ejecución paralela | `RunnableParallel` en `chains.py`: nombre + contenido, fusión RRF y comprobación en el grafo |
| Memoria | Historial conversacional + resultados referenciados en SQLite, inyectados en el estado LangGraph |
| Uso de herramientas | Lectura real de archivos, búsqueda, listado, apertura y movimiento con autorización |
| Evaluación | 30 consultas, comparación con línea base y verificaciones de seguridad |

**Documentación detallada:** `docs/ARQUITECTURA.md`, `docs/SEGURIDAD.md`, `docs/INSTALACION.md`.

**Propuesta académica original:** conservada localmente y excluida del repositorio público por privacidad de los autores.

## 8. Límites conocidos

1. Orbi es un **prototipo académico seguro**, no una copia completa de Codex. **No ejecuta terminal arbitraria ni edita proyectos de programación**.
2. Para buscar el interior de archivos debes indexarlos primero; sin Ollama, el índice léxico sigue disponible.
3. Qwen 3 4B con CPU y 8 GB puede tardar o quedarse sin memoria según la carga del sistema. Prueba `qwen3:1.7b` como alternativa.
4. La burbuja funciona como opción X11 y no está garantizada por GNOME/Wayland.
5. Las acciones de movimiento usan confirmación y validación, pero no constituyen un sistema de aislamiento resistente a usuarios maliciosos con acceso concurrente al mismo directorio. No apuntes Orbi a carpetas del sistema.
6. La memoria es local y persiste entre sesiones. La base SQLite **no está cifrada**; nunca incluyas documentos confidenciales sin autorización.
7. El documento de propuesta contempla **Orbi Inventory** como Plan B; **no forma parte del ejecutable de este ZIP**.

## 9. Pruebas del código

```bash
pip install -e '.[dev]'
pytest -q
```

Las pruebas de LangGraph se ejecutan si `langgraph` está instalado (como ocurre con la instalación normal). Las pruebas en las que se simula la ausencia de Ollama verifican rutas, controles de acceso y búsqueda léxica.

## Referencias técnicas

- LangGraph: https://docs.langchain.com/oss/python/langgraph/overview
- LangChain + Ollama: https://docs.langchain.com/oss/python/integrations/chat/ollama
- Ollama: https://docs.ollama.com/
- PySide6 / Qt: https://doc.qt.io/qtforpython-6/

---

**Licencia:** MIT (código del proyecto). Los pesos de los modelos se descargan por separado y conservan las licencias establecidas por sus respectivos autores.

### Resultados de validación

- Entorno probado: Ubuntu 26.04 LTS, Python 3.13 y CPU.
- Pruebas automatizadas: 55 superadas antes de los ajustes finales de instalación.
- Conjunto documental: 18 archivos sintéticos y 23 fragmentos.
- Experimentos E1–E3 completados con 18 casos etiquetados.
- E1: exactitud entre 75.93 % y 79.63 %.
- E2: Chain-of-Thought alcanzó 83.33 % de exactitud.
- E3: ambos diseños alcanzaron 83.33 % de éxito.
- GUI, CLI, RAG, memoria y Human-in-the-Loop verificados.
- Demostración offline y semántica verificadas.
- Paper IEEE corregido y compilado.

Los resultados experimentales se encuentran en `eval/results.json`.
Las evidencias de depuración se encuentran en `eval/debug_trace.json`.

### Reproducción de la evaluación

El comando `bash scripts/verify_submission.sh qwen3:1.7b`
permite repetir las verificaciones y los experimentos.

**Advertencia:** respalda los resultados experimentales antes de
ejecutarlo, ya que puede sobrescribir los archivos de evaluación.

La burbuja arrastrable requiere X11. En Wayland se utiliza
la ventana independiente. La instalación completa desde cero
con el instalador actualizado todavía requiere una prueba independiente.
