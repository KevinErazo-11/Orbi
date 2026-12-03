"""LCEL secuencial y paralelo: estas cadenas se invocan desde LangGraph."""
from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnableParallel
from .prompts import ROUTER_PROMPTS, QA_PROMPT, REFORMULATE_PROMPT
from .router import RouteSchema, parse_route_json


def route_chain(chat, strategy="few-shot"):
    parser = PydanticOutputParser(pydantic_object=RouteSchema)
    prompt = ROUTER_PROMPTS[strategy].partial(schema=parser.get_format_instructions())
    # Ollama limita el formato; Pydantic verifica tipos, campos y valores permitidos.
    return prompt | chat.bind(format=RouteSchema.model_json_schema()) | StrOutputParser() | RunnableLambda(parse_route_json)


def qa_chain(chat):
    return QA_PROMPT | chat | StrOutputParser()


def reformulate_chain(chat):
    return REFORMULATE_PROMPT | chat | StrOutputParser()


def retrieval_chain(tools, retriever):
    return RunnableParallel(
        name_hits=RunnableLambda(lambda query: tools.name_search(query, limit=12)),
        content_hits=RunnableLambda(lambda query: retriever.semantic_search(query, limit=12)),
    ) | RunnableLambda(lambda hits: {**hits, "results": retriever.fuse(
        hits["name_hits"], hits["content_hits"], limit=8)})
