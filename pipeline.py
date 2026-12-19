"""Single-run consolidated laboratory, read-only external access, no trading."""
import argparse, collections, hashlib, html, json, time
from pathlib import Path
from collector import Local,D1,SCHEMA,SYMBOLS,STEP,fixture,save
from research import audit,read_rows
from diagnostics import inspect
from learning import from_db, MODELS
from ranking import rank
from simulator import scenarios
from registry import manifest

VERSION='1.2'
def populate_demo(db,end,days):
    db.query(SCHEMA)
    for s in SYMBOLS:
        for t in range(end-days*86400,end,STEP): save(db,s,t,fixture(s,t))

def run(db, end, days, source):
    if end%STEP or not 1<=days<=7: raise ValueError('Janela inválida')
    start=end-days*86400
    quality={s:inspect(read_rows(db,s,start,end),start,end) for s in SYMBOLS}
    evidence=audit(db,end,days,source)
    models=from_db(db,end,days)
    ranking=rank(evidence)
    return {'version':VERSION,'source':source,'start':start,'end':end,'quality':quality,'audit':evidence,'models':models,
            'ranking':ranking,'risk_source':'FICTICIO IID','risk':scenarios(),'catalog_sha':manifest()['sha256'],
            'model_count':len(MODELS),'warning':'Pesquisa exploratória, sem previsão individual ou ordens. P-valores assumem condições de referência; janelas não sobrepostas não garantem independência. Simulação de risco usa parâmetros fictícios e não mede rentabilidade real.'}

def summary(r):
    return {'version':r['version'],'source':r['source'],'ticks':sum(v['ticks'] for v in r['quality'].values()),
            'hypotheses':len(r['ranking']),'planned_tests':r['audit']['planned_tests'],
            'available_tests':sum(t['p_adjusted'] is not None for m in r['audit']['markets'] for p in m['periods'] for t in p['tests']),
            'states':dict(collections.Counter(x['state'] for x in r['ranking'])), 'model_count':r['model_count'],
            'risk_source':r['risk_source']}

def render(r):
    e=lambda x:html.escape(str(x)); z=summary(r); fmt=lambda v:'—' if v is None else f'{v:.4g}'
    cards=''.join(f'<article><small>{e(k)}</small><strong>{e(v)}</strong></article>' for k,v in [('Ticks',z['ticks']),('Hipóteses',z['hypotheses']),('Testes calculados',f"{z['available_tests']}/{z['planned_tests']}"),('Modelos',z['model_count'])])
    q=''.join(f'<tr><td>{e(k)}</td><td>{v["ticks"]:,}</td><td>{v["coverage"]:.1%}</td><td>{v["missing"]:,}</td><td>{v["longest_gap"]}</td></tr>' for k,v in r['quality'].items())
    a=''.join(f'<tr><td>{e(x["symbol"])}</td><td>{e(x["test"])}</td><td>{e(x["state"])}</td><td>{fmt(x["worst_adjusted_p"])}</td></tr>' for x in r['ranking'])
    m=''.join(f'<tr><td>{e(k)}</td><td>{e(v.get("selected_on_validation","—"))}</td><td>{e(v["state"])}</td></tr>' for k,v in r['models']['markets'].items())
    risk=''.join(f'<tr><td>{x["payout"]:.2f}</td><td>{x["expectation_per_trial"]:.3f}</td><td>{x["negative_fraction"]:.1%}</td></tr>' for x in r['risk'])
    states=' · '.join(f'{e(k)}: {v}' for k,v in z['states'].items())
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Synthetic Lab 1.2</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#0c1421;color:#e8eff8;font:15px system-ui}}main{{max-width:1120px;margin:auto;padding:20px}}h1{{font-size:27px}}h2{{font-size:19px}}p,small{{color:#afc1d4}}section,article{{background:#162338;border:1px solid #2d415a;padding:16px;border-radius:12px;margin:12px 0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px}}article{{margin:0}}strong{{display:block;font-size:26px}}.scroll{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{padding:9px;text-align:left;border-bottom:1px solid #32445b}}.notice{{color:#ffdc96}}details summary{{cursor:pointer;font-weight:bold}}a{{color:#6cd4d4}}</style></head><body><main><h1>Synthetic Intelligence Lab v1.2</h1><p class="notice">Origem: {e(r['source'])} | sem operações financeiras</p><p>{e(r['warning'])}</p><div class="grid">{cards}</div><section><h2>Qualidade dos dados</h2><div class="scroll"><table><tr><th>Mercado</th><th>Ticks</th><th>Cobertura</th><th>Ausentes</th><th>Maior lacuna (s)</th></tr>{q}</table></div></section><section><h2>Comparação de modelos</h2><div class="scroll"><table><tr><th>Mercado</th><th>Selecionado na validação</th><th>Diagnóstico final</th></tr>{m}</table></div></section><section><h2>Auditoria de 200 hipóteses</h2><p>{states}</p><details><summary>Exibir resultados de todas as hipóteses</summary><div class="scroll"><table><tr><th>Mercado</th><th>Hipótese</th><th>Estado</th><th>Maior p ajustado</th></tr>{a}</table></div></details></section><section><h2>Referência de risco — simulação fictícia</h2><p>Probabilidade fixa de 50%; não usa estimativas do mercado. Unidades fictícias.</p><div class="scroll"><table><tr><th>Retorno por acerto</th><th>Expectativa por tentativa</th><th>Trajetórias negativas</th></tr>{risk}</table></div></section></main></body></html>'''

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',choices=['controls','demo','local','cloud'],default='controls');p.add_argument('--days',type=int,default=1);p.add_argument('--end',type=int);p.add_argument('--out',default='output');a=p.parse_args()
    end=a.end if a.end is not None else 86400 if a.source=='controls' else (int(time.time())-90)//STEP*STEP
    if end%STEP or not 1<=a.days<=7:p.error('Janela inválida')
    if a.source=='controls':db=Local(':memory:'); populate_demo(db,end,a.days);source='FICTICIO - controle gerado'
    elif a.source=='cloud':db=D1();source='API PUBLICA D1 - origem declarada, nao atestada'
    else:
        path=Path('demo.sqlite' if a.source=='demo' else 'market.sqlite')
        if not path.is_file():p.error('Banco inexistente; nao sera criado')
        db=Local(path);source='FICTICIO - banco demo' if a.source=='demo' else 'API PUBLICA LOCAL - origem declarada, nao atestada'
    try:r=run(db,end,a.days,source)
    finally:
        if isinstance(db,Local):db.db.close()
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    for name,data in [('report.json',json.dumps(r,ensure_ascii=False,indent=2)),('summary.json',json.dumps(summary(r),ensure_ascii=False,indent=2)),('painel.html',render(r))]: (out/name).write_text(data,encoding='utf-8')
    print(json.dumps(summary(r),ensure_ascii=False))
if __name__=='__main__':main()
