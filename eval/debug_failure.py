"""Fallos controlados de integración real de LangGraph, sin descargar modelos."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
from langchain_core.runnables import RunnableLambda
from langchain_core.messages import AIMessage
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbi.app import OrbiService
from orbi.config import Settings


def main():
    with TemporaryDirectory(prefix='orbi-debug-') as tmp:
        base=Path(tmp); root=base/'files'; root.mkdir()
        (root/'poisson.md').write_text('Poisson: esperanza lambda',encoding='utf-8')
        service=OrbiService(Settings(roots=[root],data_dir=base/'state',llm_enabled=False,embeddings_enabled=False))
        service.index(skip_embeddings=True)
        answers=iter(['{"intent":"search"','{"intent":"search","query":"Poisson","target":"","destination":""}'])
        chat=RunnableLambda(lambda _input,**kwargs: AIMessage(content=next(answers)))
        service.models.get_chat=lambda node='route',parameters=None: chat if node=='route' else None
        first=service.ask('Poisson','debug-json')
        assert first['router_attempts']==2 and first['files'] and first['trace'].count('route_retry')==1
        service.models.get_chat=lambda *args,**kwargs: None
        second=service.ask('Busca zzzxyzzxqv','debug-empty')
        assert not second['files'] and second['search_retries']==2 and second['trace'].count('retry_search')==2
        cases=[{'input':'Poisson','cause':'JSON truncado inyectado de forma controlada','fix':'route_retry y validación Pydantic','output':first},
               {'input':'Busca zzzxyzzxqv','cause':'No existe archivo coincidente en datos sintéticos','fix':'retry_search y límite de dos intentos adicionales','output':second}]
    (ROOT/'eval/debug_trace.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding='utf-8')
    def escape(s): return s.replace('_',r'\_')
    lines=[r'\textbf{Trazas ejecutadas (modelo controlado, no Ollama).}']
    for c in cases:
        lines.append(r'\par Entrada: '+escape(c['input'])+'. Causa: '+escape(c['cause'])+'. Corrección: '+escape(c['fix'])+'. Traza: '+r' $\to$ '.join(escape(n) for n in c['output']['trace'])+'.')
    (ROOT/'report/debug_trace.tex').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(cases,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
