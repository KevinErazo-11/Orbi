"""Enrutador mixto: reglas fiables, con clasificación LLM opcional para casos ambiguos."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Literal
import re
import json

from pydantic import BaseModel, ConfigDict, Field

from .models import ModelManager
from .files import normalize


class RouteSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    intent: Literal["search", "qa", "list", "open", "move", "help"] = Field(description="Operación solicitada")
    query: str = Field(description="Asunto que quiere encontrar o explicar el usuario")
    target: str = Field(description="Ruta de archivo o referencia al resultado previo")
    destination: str = Field(description="Ruta de destino para operaciones de mover")


@dataclass
class Route:
    intent: str
    query: str
    target: str = ""
    destination: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


def heuristic_route(question: str) -> Route:
    raw = question.strip()
    low = normalize(raw)
    if not low or low in {"ayuda", "help", "?", "comandos"}:
        return Route("help", raw)
    if re.match(r"^(abre|abrir|open|abre el|abre la)\b", low):
        return Route("open", raw, target=re.sub(r"^\s*(abre|abrir|open)\s+", "", raw, flags=re.I))
    match = re.match(r"^\s*(?:mueve|mover|move|renombra|renombrar)\s+(.+?)\s+(?:->|a|hacia|to)\s+(.+)\s*$", raw, re.I)
    if match:
        return Route("move", raw, target=match.group(1), destination=match.group(2))
    if re.match(r"^(lista|listar|list|mostrar archivos|muestra archivos|que archivos hay)\b", low):
        return Route("list", raw)
    if re.match(r"^(busca|buscar|encuentra|encontrar|localiza|find|search)\b", low):
        return Route("search", raw)
    if re.search(r"\b(que dice|que contiene|explica|explicar|resume|resumir|resumelo|resumirlo|resumen|segun|what does|summarize|explain|answer)\b", low):
        return Route("qa", raw)
    return Route("search", raw)


def needs_llm(question: str) -> bool:
    base = heuristic_route(question)
    return base.intent == "search" and not any(w in normalize(question) for w in (
        "busca", "encuentra", "localiza", "archivo", "pdf", "notebook", "find ", "search "))


def validate_route(value: dict) -> RouteSchema:
    route = RouteSchema.model_validate(value)
    if not route.query.strip() and route.intent != "help":
        raise ValueError("query vacía")
    if route.intent == "move" and (not route.target.strip() or not route.destination.strip()):
        raise ValueError("movimiento sin origen o destino")
    if route.intent == "open" and not route.target.strip():
        raise ValueError("apertura sin destino")
    return route


def parse_route_json(text: str) -> RouteSchema:
    # json.loads no intenta reparar JSON truncado ni acepta cercas Markdown.
    return validate_route(json.loads(text))


def llm_route(question, models, feedback="", strategy="few-shot") -> RouteSchema:
    from .chains import route_chain
    chat = models.get_chat("route")
    if chat is None:
        raise RuntimeError("LLM local no disponible")
    models.llm_calls += 1
    result = route_chain(chat, strategy).invoke({"question": question[:700], "feedback": feedback})
    return validate_route(result.model_dump())


def decide_route(question: str, models: ModelManager, history=None) -> Route:
    """Compatibilidad fuera del grafo; el ciclo de producción está en graph.py."""
    base = heuristic_route(question)
    if needs_llm(question) and models.get_chat("route") is not None:
        try:
            result = llm_route(question, models)
            if result.intent not in {"open", "move"}:
                return Route(**result.model_dump())
        except Exception:
            pass
    return base
