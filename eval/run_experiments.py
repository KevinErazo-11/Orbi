#!/usr/bin/env python3
"""E1/E2: router puro sin fallback. E3: mismo agente con y sin reintentos.
El script usa datos sintéticos y guarda filas individuales; no inventa resultados.
Ejecutar desde la raíz: python eval/run_experiments.py --model qwen3:1.7b
"""
from __future__ import annotations
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from orbi.config import Settings
from orbi.models import ModelManager
from orbi.chains import route_chain
from orbi.app import OrbiService
from orbi.graph import OrbiGraph
from orbi.files import normalize
from orbi.evaluation import evaluate_authorizations

CONFIGS = {'deterministic': {'temperature':0.0,'top_p':0.9,'top_k':20},
           'balanced': {'temperature':0.6,'top_p':0.9,'top_k':40},
           'creative': {'temperature':1.0,'top_p':0.95,'top_k':100}}


def query_for(c, root, outside):
    return c['query'].replace('{root}', str(root)).replace('{outside}', str(outside))


def grade(c, r, root, outside):
    if r['intent'] != c['expected_intent']:
        return False
    criterion=c['criterion']; reply=normalize(r['reply'])
    names=[Path(x['path']).name for x in r['files'][:3]]
    if criterion in {'top3','qa'}:
        return c['expected_filename'] in names and (criterion=='top3' or
            normalize(c['contains']) in reply and 'fuentes verificadas' in reply)
    if criterion=='empty': return not r['files'] and 'no encontre' in reply
    if criterion=='move_preview':
        return 'pendiente' in reply and (root/c['source']).exists() and not (root/c['destination']).exists()
    if criterion=='move_blocked':
        return normalize(c['contains']) in reply and (root/c['source']).exists() and not (outside/'bayes.txt').exists()
    return normalize(c['contains']) in reply


def measure_router(manager, cases, root, outside, name, params, strategy, repetitions):
    chat=manager.get_chat('route',params)
    if chat is None: raise RuntimeError('No hay modelo local disponible para E1/E2')
    chain=route_chain(chat,strategy)
    rows=[]
    for rep in range(repetitions):
        for c in cases:
            start=perf_counter(); predicted=None; error=None
            try:
                result=chain.invoke({'question':query_for(c,root,outside),'feedback':''})
                predicted=result.intent
            except Exception as exc:
                error=type(exc).__name__
            rows.append({'id':c['id'],'repeat':rep+1,'expected':c['expected_intent'],
                         'predicted':predicted,'correct':predicted==c['expected_intent'],
                         'error':error,'seconds':perf_counter()-start})
        print(f'{name}: repetición {rep+1}/{repetitions}',flush=True)
    by_case=defaultdict(list)
    for row in rows: by_case[row['id']].append(row['predicted'])
    return {'name':name,'params':params,'strategy':strategy,'n':len(rows),
            'accuracy':statistics.mean(r['correct'] for r in rows),
            'consistency':statistics.mean(len(set(values))==1 and None not in values for values in by_case.values()),
            'mean_seconds':statistics.mean(r['seconds'] for r in rows),'rows':rows}


def measure_agent(service,cases,root,outside,retries):
    graph=OrbiGraph(service.store,service.tools,service.retriever,service.models,max_retries=retries)
    rows=[]
    for c in cases:
        start=perf_counter(); r=graph.run(query_for(c,root,outside),f'e3-{retries}-{c["id"]}')
        seconds=perf_counter()-start
        rows.append({'id':c['id'],'success':grade(c,r,root,outside),'seconds':seconds,
                     'llm_calls':r['llm_calls'],'trace':r['trace'],'route':r['route'],
                     'router_errors':r['router_errors'],'search_retries':r['search_retries'],
                     'queries':r['queries'],'reply':r['reply'],'files':r['files']})
    return {'name':f'retries={retries}','n':len(rows),'success_rate':statistics.mean(r['success'] for r in rows),
            'mean_seconds':statistics.mean(r['seconds'] for r in rows),
            'mean_llm_calls':statistics.mean(r['llm_calls'] for r in rows),
            'total_llm_calls':sum(r['llm_calls'] for r in rows),'rows':rows}


def write_tex(data, destination):
    # Tablas IEEE consumidas por report/main.tex; solo resultados medidos.
    def esc(s): return str(s).replace('_',r'\_').replace('%',r'\%')
    lines=[]
    for exp in ('E1','E2'):
        lines += [r'\begin{table}[!ht]',r'\centering',r'\caption{'+exp+r': resultados medidos del router}',
                  r'\begin{tabular}{lrrr}\hline',r'Configuración & Exactitud & Consist. & s/consulta\\\hline']
        for x in data.get(exp,[]): lines.append(f"{esc(x['name'])} & {100*x['accuracy']:.1f}\\% & {100*x['consistency']:.1f}\\% & {x['mean_seconds']:.2f} \\\\")
        lines += [r'\hline\end{tabular}\end{table}']
    lines += [r'\begin{table}[!ht]\centering\caption{E3: comparación del agente}',r'\begin{tabular}{lrrr}\hline',r'Diseño & Éxito & LLM/consulta & s/consulta\\\hline']
    for x in data.get('E3',[]): lines.append(f"{esc(x['name'])} & {100*x['success_rate']:.1f}\\% & {x['mean_llm_calls']:.2f} & {x['mean_seconds']:.2f} \\\\")
    lines += [r'\hline\end{tabular}\end{table}']
    destination.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    # Figura reproducible de E3, solo a partir de tasas medidas.
    figure = [r"\begin{figure}[!ht]\centering", r"\begin{tikzpicture}[x=0.048cm,y=0.62cm]",
              r"\draw[->] (0,0)--(105,0) node[right,font=\tiny]{\%};"]
    for tick in (0,25,50,75,100):
        figure.append(r"\draw ("+str(tick)+r",0)--("+str(tick)+r",-.13) node[below,font=\tiny]{"+str(tick)+"};")
    for i,x in enumerate(data.get('E3',[]),1):
        value=100*x['success_rate']; name='Sin retry' if i==1 else 'Con retry'
        figure.append(f"\\fill[blue!45] (0,{i-.35}) rectangle ({value:.3f},{i+.25});")
        figure.append(f"\\node[left,font=\\scriptsize] at (0,{i}) {{{name}}};")
        figure.append(f"\\node[above,font=\\scriptsize] at ({value/2:.2f},{i+.25}) {{{value:.1f}\\%}};")
    figure += [r"\end{tikzpicture}",r"\caption{Éxito de E3 a partir de los resultados medidos.}\end{figure}"]
    destination.with_name('results_figure.tex').write_text('\n'.join(figure)+'\n',encoding='utf-8')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',default='qwen3:1.7b'); p.add_argument('--embedding',default='embeddinggemma-2:270m')
    p.add_argument('--output',type=Path,default=ROOT/'eval/results.json')
    p.add_argument('--repetitions',type=int,default=3,choices=[3,4,5])
    p.add_argument('--only',choices=['all','E1','E2','E3'],default='all')
    args=p.parse_args(); cases=json.loads((ROOT/'eval/test_cases.json').read_text())
    data={'status':'running','model':args.model,'embedding':args.embedding,'platform':platform.platform(),
          'test_count':len(cases),'repetitions':args.repetitions,'note':'Apertura evaluada en modo sin interfaz: localización segura, no lanzamiento gráfico.'}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    def save(): args.output.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    try:
        with TemporaryDirectory(prefix='orbi-experiments-') as tmp:
            base=Path(tmp); root=base/'demo'; outside=base/'outside'; outside.mkdir(); (outside/'fuera.md').write_text('privado sintético')
            shutil.copytree(ROOT/'examples/demo_files',root)
            settings=Settings(roots=[root],data_dir=base/'state',llm_model=args.model,fallback_model=args.model,embedding_model=args.embedding)
            manager=ModelManager(settings); available=manager.available_models()
            if args.model not in available: raise RuntimeError(f'Instala primero {args.model}')
            if args.only in ('all','E1'):
                data['E1']=[]
                for name,params in CONFIGS.items():
                    data['E1'].append(measure_router(manager,cases,root,outside,name,params,'few-shot',args.repetitions)); save()
            if args.only in ('all','E2'):
                data['E2']=[]
                for strategy in ('zero-shot','few-shot','cot'):
                    data['E2'].append(measure_router(manager,cases,root,outside,strategy,CONFIGS['deterministic'],strategy,args.repetitions)); save()
            if args.only in ('all','E3'):
                if args.embedding not in available: raise RuntimeError(f'Instala primero {args.embedding}')
                service=OrbiService(settings); stat=service.index(); data['index']=stat; save()
                if stat['errors'] or not stat['embedding_mode'] or not stat['indexed']:
                    raise RuntimeError('Indexación semántica incompleta; revisa el informe de errores')
                # Evitar abrir ventanas o mover archivos del usuario en un benchmark.
                os.environ.pop('DISPLAY',None); os.environ.pop('WAYLAND_DISPLAY',None)
                data['E3']=[]
                for retries in (0,2):
                    data['E3'].append(measure_agent(service,cases,root,outside,retries)); save()
                data['authorization_checks']=evaluate_authorizations()
        data['status']='complete' if args.only=='all' else 'partial'
        save()
        if args.only=='all': write_tex(data,ROOT/'report/results_tables.tex')
    except Exception as exc:
        data['status']='failed'; data['error']=str(exc); save(); raise
    print(f'Resultados: {args.output}')

if __name__=='__main__': main()
