"""Flujo REAL de LangGraph con enrutamiento, ramas paralelas y verificación de acciones."""
from __future__ import annotations

from pathlib import Path
import json
import re
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from .files import FileTools, normalize, tokens
from .models import ModelManager
from .retrieval import Retriever
from .router import heuristic_route, needs_llm, llm_route, validate_route
from .chains import retrieval_chain, qa_chain, reformulate_chain
from .security import AccessDenied, ensure_allowed
from .storage import Store


class AgentState(TypedDict, total=False):
    question: str
    session_id: str
    history: list[dict]
    route: dict
    query: str
    name_hits: list[dict]
    content_hits: list[dict]
    results: list[dict]
    reply: str
    route_attempts: int
    route_errors: list[str]
    route_valid: bool
    route_method: str
    search_retries: int
    queries: list[str]
    trace: list[str]


HELP = """Soy Orbi, tu asistente local de archivos.
Ejemplos:
  Busca el PDF sobre distribución de Poisson
  ¿Qué dice mi informe de DQN?
  Lista los archivos
  Abre el segundo                    (después de una búsqueda)
  Mueve /ruta/origen.pdf -> /ruta/destino.pdf
  orbi approve CODIGO               (solo después de revisar la vista previa)
  orbi index                         (indexa documentos por contenido)
Solo accedo a carpetas autorizadas. Nunca borro archivos ni ejecuto comandos arbitrarios."""


class OrbiGraph:
    def __init__(self, store: Store, tools: FileTools, retriever: Retriever, models: ModelManager, max_retries: int = 2):
        self.store = store
        self.tools = tools
        self.retriever = retriever
        self.models = models
        self.max_retries = max_retries
        self.parallel = retrieval_chain(tools, retriever)
        self.graph = self._create_graph()

    def _create_graph(self):
        builder = StateGraph(AgentState)
        nodes = {"route": self._route, "route_check": self._route_check,
                 "route_retry": self._route_retry, "search": self._retrieve,
                 "qa": self._retrieve, "action": self._action,
                 "merge": self._merge, "check_results": self._check_results,
                 "retry_search": self._retry_search, "respond": self._respond}
        for name, fn in nodes.items():
            builder.add_node(name, self._traced(name, fn))
        builder.add_edge(START, "route")
        builder.add_edge("route", "route_check")
        builder.add_conditional_edges("route_check", self._branches,
            {key: key for key in ("route_retry", "search", "qa", "action")})
        builder.add_edge("route_retry", "route")
        builder.add_edge("search", "merge")
        builder.add_edge("qa", "merge")
        builder.add_edge("merge", "check_results")
        builder.add_conditional_edges("check_results", self._after_search,
            {"retry_search": "retry_search", "respond": "respond"})
        builder.add_conditional_edges("retry_search", lambda s: s["route"]["intent"],
            {"search": "search", "qa": "qa"})
        builder.add_edge("respond", END)
        builder.add_edge("action", END)
        return builder.compile()

    @staticmethod
    def _traced(name, fn):
        def node(state):
            return {**fn(state), "trace": [*state.get("trace", []), name]}
        return node

    def _route(self, state: AgentState) -> dict:
        question = state["question"]
        base = heuristic_route(question)
        if not needs_llm(question) or (not state.get("route_attempts") and self.models.get_chat("route") is None):
            return {"route": base.as_dict(), "route_valid": True, "route_method": "heuristic"}
        attempts = state.get("route_attempts", 0) + 1
        errors = state.get("route_errors", [])
        try:
            route = llm_route(question, self.models, "Devuelve JSON válido según el esquema." if errors else "")
            if route.intent in {"open", "move"}:
                raise ValueError("Acción física no autorizada por una regla explícita")
            return {"route": route.model_dump(), "route_attempts": attempts,
                    "route_valid": True, "route_method": "llm"}
        except Exception as exc:
            # No se ejecuta ninguna herramienta a partir de JSON inválido.
            return {"route_valid": False, "route_attempts": attempts,
                    "route_errors": [*errors, type(exc).__name__]}

    def _route_check(self, state: AgentState) -> dict:
        if not state.get("route_valid"):
            if state.get("route_attempts", 0) <= self.max_retries:
                return {}
            route = heuristic_route(state["question"]).as_dict()
            method = "fallback"
        else:
            route = state["route"]
            method = state["route_method"]
        # R9: todas las rutas (incluidas reglas y fallback) pasan por Pydantic.
        route = validate_route(route).model_dump(mode="json")
        return {"route": route, "route_valid": True, "route_method": method,
                "query": route["query"], "queries": [route["query"]]}

    @staticmethod
    def _route_retry(state: AgentState) -> dict:
        return {}  # La arista vuelve a route, que recibe feedback correctivo.

    @staticmethod
    def _branches(state: AgentState) -> str:
        if not state.get("route_valid"):
            return "route_retry"
        intent = state["route"]["intent"]
        return intent if intent in {"search", "qa"} else "action"

    def _retrieve(self, state: AgentState) -> dict:
        return self.parallel.invoke(state["query"])

    @staticmethod
    def _check_results(state: AgentState) -> dict:
        return {}  # El resultado se comprueba en la arista condicional.

    def _after_search(self, state: AgentState) -> str:
        if not state.get("results") and state.get("search_retries", 0) < self.max_retries:
            return "retry_search"
        return "respond"

    def _retry_search(self, state: AgentState) -> dict:
        previous = state.get("queries", [])
        attempt = state.get("search_retries", 0) + 1
        query = ""
        # Primera recuperación: eliminar palabras de comando, sin inventar términos.
        if attempt == 1:
            query = " ".join(tokens(state["question"]))
        if not query or normalize(query) in {normalize(x) for x in previous}:
            chat = self.models.get_chat("reformulate")
            if chat is not None:
                try:
                    self.models.llm_calls += 1
                    query = reformulate_chain(chat).invoke({"question": state["question"][:700],
                        "query": state["query"], "previous": " | ".join(previous)})[:500].strip()
                except Exception:
                    query = ""
        if not query or normalize(query) in {normalize(x) for x in previous}:
            # Fallback determinista: último concepto significativo, conservando extensión si existe.
            from .files import desired_extension
            words = tokens(state["question"])
            query = " ".join(words[-2:]) or state["query"]
            ext = desired_extension(state["question"])
            if ext and ext.lstrip(".") not in query.split():
                query += " " + ext.lstrip(".")
        return {"query": query, "queries": [*previous, query], "search_retries": attempt,
                "name_hits": [], "content_hits": [], "results": []}

    def _merge(self, state: AgentState) -> dict:
        # Memoria contextual: "¿qué dice el segundo?" reutiliza la búsqueda anterior.
        if state["route"]["intent"] == "qa":
            reference = normalize(state["question"])
            if re.search(r"\b(primero|primera|segundo|segunda|tercero|tercera|ese|esa|este|esta|" 
                         r"anterior|resumelo|resumirlo)\b", reference):
                target = reference
                if not re.search(r"\b(primero|primera|segundo|segunda|tercero|tercera)\b", reference):
                    target = "primero"
                try:
                    path = self._resolve_target(target, state["session_id"])
                    snippet = self.tools.read_file(path, max_chars=2000)
                    return {"results": [{"path": path, "score": 1.0, "snippet": snippet,
                                         "location": "referencia previa", "source": "memory"}]}
                except (AccessDenied, FileNotFoundError, OSError, ValueError):
                    pass
        return {"results": state.get("results", [])}

    def _respond(self, state: AgentState) -> dict:
        hits = state.get("results", [])
        if not hits:
            return {"reply": ("No encontré archivos relacionados en las carpetas autorizadas. "
                              "Si buscas por contenido, ejecuta primero 'orbi index'. "
                              "Puedes agregar una carpeta con 'orbi config add-root RUTA'.")}
        lines = []
        for i, hit in enumerate(hits, 1):
            snippet = " ".join(hit.get("snippet", "").split())[:180]
            loc = hit.get("location", "")
            lines.append(f"[{i}] {hit['path']}" + (f" ({loc})" if loc and loc != "nombre" else "") +
                         (f"\n    Evidencia: {snippet}" if snippet else ""))
        sources = "\n".join(lines)
        if state["route"]["intent"] == "search":
            return {"reply": "Encontré estos archivos:\n\n" + sources +
                    "\n\nPuedes indicar 'abre el segundo' o preguntar por el contenido de uno."}
        excerpts = []
        for i, hit in enumerate(hits[:4], 1):
            snippet = hit.get("snippet", "")
            if not snippet:
                try:
                    snippet = self.tools.read_file(hit["path"], max_chars=900)
                except Exception:
                    continue
            excerpts.append(f"[{i}] Archivo: {hit['path']} | {hit.get('location','')}\n{snippet[:1100]}")
        if not excerpts:
            return {"reply": "Encontré archivos, pero no pude obtener extractos verificables:\n" + sources}
        response = None
        chat = self.models.get_chat("qa")
        if chat is not None:
            try:
                self.models.llm_calls += 1
                response = qa_chain(chat).invoke({"question": state["question"][:700],
                    "excerpts": "\n\n".join(excerpts),
                    "history": [("human" if h["role"] == "user" else "ai", h["content"][:450])
                                for h in state.get("history", [])[-4:]]})
            except Exception:
                response = None
        if not response:
            response = ("No hay un LLM local disponible para redactar la respuesta. "
                        "Estos son los extractos más relevantes:\n" + "\n\n".join(excerpts)[:2200])
        return {"reply": response + "\n\nFuentes verificadas:\n" + sources}

    def _resolve_target(self, target: str, session: str) -> str:
        raw = target.strip().strip("\"'")
        recent = self.store.recent(session)
        clean = normalize(raw)
        ordinals = {
            "primero": 0, "primera": 0, "primer": 0, "1": 0,
            "segundo": 1, "segunda": 1, "2": 1,
            "tercero": 2, "tercera": 2, "3": 2,
            "cuarto": 3, "cuarta": 3, "4": 3,
            "quinto": 4, "quinta": 4, "5": 4,
        }
        for word, index in ordinals.items():
            if re.search(r"\b" + re.escape(word) + r"\b", clean) and len(recent) > index:
                return str(ensure_allowed(recent[index], self.tools.settings.roots))
        path = Path(raw).expanduser()
        if path.is_absolute():
            return str(ensure_allowed(path, self.tools.settings.roots))
        # Nombres únicos de archivos hallados previamente.
        matching = [p for p in recent if normalize(Path(p).name) == normalize(raw) or
                    normalize(Path(p).stem) == normalize(raw)]
        if len(matching) == 1:
            return str(ensure_allowed(matching[0], self.tools.settings.roots))
        raise AccessDenied("Primero busca el archivo y luego usa 'abre el segundo' o proporciona su ruta absoluta")

    def _action(self, state: AgentState) -> dict:
        route = state["route"]
        intent = route["intent"]
        session = state["session_id"]
        try:
            if intent == "list":
                return {"reply": self.tools.list_files()}
            if intent == "help":
                return {"reply": HELP}
            if intent == "open":
                return {"reply": self.tools.open_file(self._resolve_target(route["target"], session), session)}
            if intent == "move":
                source = self._resolve_target(route["target"], session)
                return {"reply": self.tools.propose_move(source, route["destination"].strip().strip("\"'"), session)}
            return {"reply": HELP}
        except (AccessDenied, OSError, ValueError, FileNotFoundError) as exc:
            return {"reply": f"No se ejecutó ninguna operación: {exc}"}

    def run(self, question: str, session_id: str = "default") -> dict:
        history = self.store.history(session_id, limit=8)
        before = self.models.llm_calls
        state = self.graph.invoke({"question": question, "session_id": session_id, "history": history,
                                   "trace": [], "route_attempts": 0, "route_errors": [], "search_retries": 0},
                                  config={"recursion_limit": 50})
        results = state.get("results", [])
        if results and (state.get("route", {}).get("intent") == "search" or not self.store.recent(session_id)):
            # Una pregunta sobre el primer resultado no elimina el resto de la lista previa.
            self.store.set_recent(session_id, [hit["path"] for hit in results])
        reply = state.get("reply", "No pude procesar la solicitud.")
        self.store.add_message(session_id, "user", question)
        self.store.add_message(session_id, "assistant", reply)
        self.store.log(session_id, state.get("route", {}).get("intent", "unknown"), question[:200])
        diagnostics = {"route": state["route"], "routing_method": state["route_method"],
                       "router_attempts": state.get("route_attempts", 0),
                       "router_errors": state.get("route_errors", []),
                       "search_retries": state.get("search_retries", 0), "queries": state.get("queries", []),
                       "trace": state.get("trace", []), "llm_calls": self.models.llm_calls - before}
        self.store.log(session_id, "router_output", json.dumps(diagnostics, ensure_ascii=False))
        return {"reply": reply, "intent": state["route"]["intent"],
                "files": results, "model": self.models.selected_model, **diagnostics}
