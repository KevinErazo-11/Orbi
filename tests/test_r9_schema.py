import pytest
from orbi.router import parse_route_json, validate_route, heuristic_route
from orbi.models import NODE_PARAMETERS

@pytest.mark.parametrize('bad', ['not json', '{"intent":"search"', '{"intent":"search","query":"x"}',
    '{"intent":"delete","query":"x","target":"","destination":""}',
    '{"intent":"search","query":1,"target":"","destination":""}',
    '{"intent":"search","query":"","target":"","destination":""}',
    '{"intent":"move","query":"move","target":"x","destination":""}'])
def test_invalid_json_rejected(bad):
    with pytest.raises(ValueError):
        parse_route_json(bad)

@pytest.mark.parametrize('text', ['Busca Poisson','¿Qué dice el primero?','Lista archivos','Abre el primero','Mueve /a.txt -> /b.txt','ayuda',''])
def test_all_heuristics_validated(text):
    route = validate_route(heuristic_route(text).as_dict())
    assert parse_route_json(route.model_dump_json()) == route

def test_parameters():
    assert set(NODE_PARAMETERS) == {'route','qa','reformulate'}
    assert all(set(p)=={'temperature','top_p','top_k'} for p in NODE_PARAMETERS.values())
