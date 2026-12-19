"""Offline statistical audit; no trading, forecasts, or financial operations."""
import argparse, collections, html, json, math, re, time
from pathlib import Path
from collector import Local, D1, SYMBOLS, STEP, unpack, SCHEMA

MIN_TICKS=1000
MIN_COVERAGE=.95
ALPHA=.05

def chi_tail(x,df):
    # Gamma survival for positive integer degrees of freedom.
    if x<0 or df<1: raise ValueError('Invalid statistic')
    z=x/2
    if z==0: return 1.
    a=df/2
    base=.5 if df%2 else 1.
    q=math.erfc(math.sqrt(z)) if df%2 else math.exp(-z)
    while base<a:
        q+=math.exp(base*math.log(z)-z-math.lgamma(base+1))
        base+=1
    return min(1.,q)

def holm(items):
    valid=sorted((r for r in items if r['p'] is not None),key=lambda r:r['p'])
    # Count all planned hypotheses, including unavailable tests, conservatively.
    prev=0.
    for i,r in enumerate(valid):
        prev=max(prev,min(1.,r['p']*(len(items)-i)))
        r['p_adjusted']=prev
    for r in items:
        if r['p'] is None: r['p_adjusted']=None

def read_rows(db,symbol,start,end):
    # Small bounded pages by interval; check checksums and recorded tick count.
    for left in range(start,end,24*STEP):
        right=min(left+24*STEP,end)
        for b in db.query('SELECT start,n,payload,sha FROM blocks WHERE symbol=? AND start>=? AND start<? ORDER BY start',(symbol,left,right)):
            rows=unpack(b['payload'],b['sha'])
            if len(rows)!=b['n']: raise ValueError('Block count mismatch')
            prev=None
            for t,q in rows:
                if not isinstance(t,int) or not b['start']<=t<b['start']+STEP or prev is not None and t<=prev or not isinstance(q,str) or not re.fullmatch(r'-?\d+(?:\.\d+)?',q): raise ValueError('Invalid stored tick')
                prev=t
                yield t,int(q[-1])

def analyze(rows,start,end):
    freq=[0]*10; pairs=[[0]*10 for _ in range(10)]; n=0; last=None; pending=None; gaps=0; history=collections.deque(maxlen=21); lag_counts=[[0,0,0] for _ in range(10)]
    for t,d in rows:
        if not start<=t<end or last is not None and t<=last or not 0<=d<=9: raise ValueError('Invalid sequence')
        if last is not None and t!=last+1: gaps+=1; pending=None; history.clear()
        history.append(d)
        for lag in range(1,11):
            # Disjoint pairs in contiguous runs, avoiding reused observations per lag.
            if len(history)>lag and (t//lag)%2==1:
                old=history[-lag-1]; c=lag_counts[lag-1]; c[0]+=1; c[1]+=int(old==d); c[2]+=int(old%2==d%2)
        freq[d]+=1;n+=1
        if pending is None: pending=d
        else: pairs[pending][d]+=1;pending=None
        last=t
    coverage=n/(end-start)
    ok=n>=MIN_TICKS and MIN_COVERAGE<=coverage<=1
    reason=None if ok else 'Amostra ou cobertura insuficiente'
    tests=[]
    def put(name,effect,p,why=None): tests.append(dict(test=name,effect=effect,p=p if ok else None,reason=reason or why))
    if n:
        for d,c in enumerate(freq):
            z=(c-n*.1)/math.sqrt(n*.09)
            put(f'Digito {d}',c/n-.1,math.erfc(abs(z)/math.sqrt(2)))
        even=sum(freq[::2]); z=(even-n*.5)/math.sqrt(n*.25)
        put('Paridade',even/n-.5,math.erfc(abs(z)/math.sqrt(2)))
        x=sum((c-n/10)**2/(n/10) for c in freq)
        put('Uniformidade global',math.sqrt(x/n),chi_tail(x,9))
    else:
        for name in [*(f'Digito {d}' for d in range(10)),'Paridade','Uniformidade global']: put(name,None,None)
    pr=[sum(r) for r in pairs];pc=[sum(r[j] for r in pairs) for j in range(10)];m=sum(pr)
    rr=[i for i in range(10) if pr[i]]; cc=[j for j in range(10) if pc[j]]
    expected=[(i,j,pr[i]*pc[j]/m) for i in rr for j in cc] if m else []
    if len(rr)>1 and len(cc)>1 and expected and min(e for i,j,e in expected)>=5:
        x=sum((pairs[i][j]-e)**2/e for i,j,e in expected)
        put('Independencia de pares',math.sqrt(x/(m*min(len(rr)-1,len(cc)-1))),chi_tail(x,(len(rr)-1)*(len(cc)-1)))
    else: put('Independencia de pares',None,None,'Contagens esperadas insuficientes')
    def binary(name,k,total,prob):
        if total*min(prob,1-prob)<10: put(name,None,None,'Amostra insuficiente'); return
        effect=k/total-prob
        put(name,effect,math.erfc(abs(effect)*math.sqrt(total/(prob*(1-prob)))/math.sqrt(2)))
    for lag,(total,k,_) in enumerate(lag_counts,1): binary(f'Igualdade lag {lag}',k,total,.1)
    for lag,(total,_,k) in enumerate(lag_counts,1): binary(f'Paridade lag {lag}',k,total,.5)
    for threshold in range(1,8): binary(f'Digito abaixo de {threshold}',sum(freq[:threshold]),n,threshold/10)
    return dict(n=n,coverage=coverage,gaps=gaps,frequencies=freq,nonoverlapping_pairs=m,tests=tests)

def conclusion(trio,index):
    if any(t['p_adjusted'] is None for t in trio): return 'INCONCLUSIVO'
    if all(t['p_adjusted']<=ALPHA for t in trio) and (index in (11,12) or all(t['effect']*trio[0]['effect']>0 for t in trio)):
        return 'ANOMALIA REPLICADA - investigar'
    return 'SEM EVIDENCIA REPLICADA'

def audit(db,end,days,source,symbols=SYMBOLS):
    if end%STEP or not 1<=days<=7: raise ValueError('Invalid window')
    blocks=days*48; first=end-blocks*STEP
    cuts=[first,first+int(blocks*.6)*STEP,first+int(blocks*.8)*STEP,end]
    alltests=[]; markets=[]
    for symbol in symbols:
        periods=[]
        for label,a,b in zip(('Desenvolvimento','Validacao','Teste final'),cuts,cuts[1:]):
            data=analyze(read_rows(db,symbol,a,b),a,b)
            periods.append(dict(label=label,start=a,end=b,**data));alltests.extend(data['tests'])
        markets.append(dict(symbol=symbol,periods=periods))
    holm(alltests)
    candidates=[]
    for m in markets:
        for i,t in enumerate(m['periods'][0]['tests']):
            trio=[p['tests'][i] for p in m['periods']]
            state=conclusion(trio,i)
            candidates.append(dict(symbol=m['symbol'],test=t['test'],state=state))
    return dict(source=source,days=days,cutpoints=cuts,alpha=ALPHA,planned_tests=len(alltests),markets=markets,conclusions=candidates,warning='Auditoria exploratoria. Hipoteses de referencia e p-valores aproximados; dependencia temporal residual pode invalidar inferencia. Repetir janelas gera novos testes; anomalias nao demonstram previsibilidade ou retorno.')

def make_html(r):
    esc=lambda x:html.escape(str(x))
    fmt=lambda x:'—' if x is None else f'{x:.4g}'
    out=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Auditoria estatística v1.0</title><style>body{font:16px system-ui;background:#101827;color:#e4edf8;margin:0;padding:24px}main{max-width:1100px;margin:auto}h1{font-size:28px}section{background:#182337;border:1px solid #344258;border-radius:12px;padding:16px;margin:16px 0;overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:8px;text-align:left;border-bottom:1px solid #344258}small{color:#b8c6d8}.notice{color:#ffdb91} </style><main><h1>Synthetic Intelligence Lab v1.0</h1>']
    out.append(f'<p class="notice">Origem: {esc(r["source"])} — pesquisa, sem operações financeiras.</p><p>{r["planned_tests"]} testes planejados; correção de Holm global. {esc(r["warning"])}</p>')
    for m in r['markets']:
        out.append(f'<section><h2>{esc(m["symbol"])}</h2><table><tr><th>Período</th><th>Ticks</th><th>Cobertura</th><th>Lacunas internas</th></tr>')
        for p in m['periods']:out.append(f'<tr><td>{esc(p["label"])}</td><td>{p["n"]:,}</td><td>{p["coverage"]:.1%}</td><td>{p["gaps"]}</td></tr>')
        out.append('</table><h3>Hipóteses — p ajustado por período</h3><table><tr><th>Hipótese</th><th>Desenv.</th><th>Validação</th><th>Teste final</th><th>Conclusão</th></tr>')
        for i,t in enumerate(m['periods'][0]['tests']):
            trio=[p['tests'][i] for p in m['periods']];c=next(c for c in r['conclusions'] if c['symbol']==m['symbol'] and c['test']==t['test'])
            out.append('<tr><td>'+esc(t['test'])+'</td>'+''.join('<td>'+fmt(v['p_adjusted'])+'</td>' for v in trio)+'<td>'+esc(c['state'])+'</td></tr>')
        out.append('</table></section>')
    return ''.join(out)+'</main></html>'

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',choices=['demo','local','cloud'],default='demo');p.add_argument('--days',type=int,default=1);p.add_argument('--end',type=int);a=p.parse_args()
    end=a.end if a.end is not None else (int(time.time())-90)//STEP*STEP
    if a.source=='cloud':db=D1()
    else:
        path=Path('demo.sqlite' if a.source=='demo' else 'market.sqlite')
        if not path.is_file():p.error('Banco inexistente; execute a coleta primeiro.')
        db=Local(path)
    r=audit(db,end,a.days,{'demo':'FICTICIO','local':'API PUBLICA LOCAL - origem declarada pelo coletor','cloud':'API PUBLICA D1 - origem declarada pelo coletor'}[a.source])
    Path('research.json').write_text(json.dumps(r,indent=2,ensure_ascii=False));Path('research.html').write_text(make_html(r))
    print(collections.Counter(c['state'] for c in r['conclusions']))
if __name__=='__main__':main()
