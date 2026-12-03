"""Integración real de LangGraph con respuestas de modelo controladas, sin Ollama."""
import pytest
pytest.importorskip('langgraph')
from langchain_core.runnables import RunnableLambda
from langchain_core.messages import AIMessage
from orbi.app import OrbiService
from orbi.config import Settings
from orbi.router import validate_route
from orbi.graph import OrbiGraph

@pytest.fixture
def service(tmp_path):
    root=tmp_path/'docs'; root.mkdir()
    (root/'poisson.md').write_text('La esperanza y varianza de Poisson son lambda')
    s=OrbiService(Settings(roots=[root],data_dir=tmp_path/'db',llm_enabled=False,embeddings_enabled=False))
    s.index(skip_embeddings=True)
    return s

def fake_chat(service, answers):
    answers=iter(answers)
    chat=RunnableLambda(lambda prompt, **kwargs: AIMessage(content=next(answers)))
    service.models.get_chat=lambda node='route',parameters=None: chat if node=='route' else None

GOOD='{"intent":"search","query":"Poisson","target":"","destination":""}'

def test_json_retry_recovers(service):
    fake_chat(service,['{broken', GOOD])
    r=service.ask('Poisson')
    assert r['route']['intent']=='search' and r['files']
    assert r['router_attempts']==2 and r['trace'].count('route_retry')==1
    assert r['routing_method']=='llm'
    validate_route(r['route'])
    print('TRACE_R7_JSON', r['trace'], r['router_errors'])

def test_json_retry_exhausted(service):
    fake_chat(service,['{broken']*3)
    r=service.ask('Poisson')
    assert r['router_attempts']==3 and r['routing_method']=='fallback'
    assert r['trace'].count('route_retry')==2 and r['files']

def test_llm_cannot_authorize_move(service):
    fake_chat(service,['{"intent":"move","query":"x","target":"/tmp/a","destination":"/tmp/b"}']*3)
    r=service.ask('Poisson')
    assert r['routing_method']=='fallback' and r['route']['intent']=='search'
    assert 'action' not in r['trace']

def test_empty_search_recovers(service,monkeypatch):
    original=service.agent.parallel
    calls=[]
    def retrieve(query):
        calls.append(query)
        if len(calls)==1:
            return {'name_hits':[],'content_hits':[],'results':[]}
        return original.invoke('Poisson')
    monkeypatch.setattr(service.agent,'parallel',RunnableLambda(retrieve))
    r=service.ask('Busca documento de Poisson')
    assert r['files'] and r['search_retries']==1 and len(calls)==2
    assert r['trace'].count('check_results')==2
    print('TRACE_R7_SEARCH',r['trace'],r['queries'])

def test_empty_search_stops(service):
    r=service.ask('Busca zzzxyzzxqv')
    assert not r['files'] and r['search_retries']==2 and r['trace'].count('retry_search')==2
    assert r['trace'][-1]=='respond'

def test_no_retry_control(service):
    g=OrbiGraph(service.store,service.tools,service.retriever,service.models,max_retries=0)
    r=g.run('Busca zzzxyzzxqv')
    assert r['search_retries']==0 and 'retry_search' not in r['trace']
