"""Offline comparison of digit-distribution models; aggregate diagnostics only."""
import argparse, collections, html, json, math, random, time
from pathlib import Path
from collector import Local, D1, STEP, SYMBOLS
from research import read_rows

# Fixed search space; not tuned on the final holdout.
MODELS = ('uniforme', 'marginal', 'contexto_1', 'contexto_2', 'paridade_1', 'contexto_1_s200', 'contexto_2_s200', 'paridade_1_s200', 'soma_2', 'igualdade_2')
CONTEXTUAL = MODELS[2:]
MIN_ROWS = 1000
MIN_COVERAGE = .95
MIN_BLOCKS = 5
SHRINKAGE = 50

def examples(rows, start, end):
    prev = None; history = []
    for t, d in rows:
        if not isinstance(t,int) or not isinstance(d,int) or not start <= t < end or not 0 <= d < 10 or (prev is not None and t <= prev):
            raise ValueError('invalid tick order or digit')
        if prev is None or t != prev + 1: history = []
        if len(history) == 2: yield t, tuple(history), d
        history = (history + [d])[-2:]; prev = t

def key(model, ctx):
    model=model.removesuffix('_s200')
    if model == 'soma_2': return (ctx[0]+ctx[1])%10
    if model == 'igualdade_2': return ctx[0]==ctx[1]
    if model == 'contexto_1': return ctx[-1]
    if model == 'contexto_2': return ctx
    if model == 'paridade_1': return ctx[-1] % 2
    raise ValueError('unknown context')

class Models:
    def __init__(self, samples):
        self.counts = [1] * 10; self.tables = {m: collections.defaultdict(lambda:[0]*10) for m in CONTEXTUAL}
        for _, ctx, d in samples:
            self.counts[d] += 1
            for m in CONTEXTUAL: self.tables[m][key(m,ctx)][d] += 1
        n = sum(self.counts)
        self.marginal = tuple(c/n for c in self.counts)
        self.cache = {}
    def distribution(self, model, ctx):
        if model == 'uniforme': return (.1,) * 10
        if model == 'marginal': return self.marginal
        k = key(model,ctx); ck = (model,k)
        if ck not in self.cache:
            c = self.tables[model].get(k,[0]*10); strength=200 if model.endswith('_s200') else SHRINKAGE; total = sum(c)+strength
            self.cache[ck] = tuple((v+strength*p)/total for v,p in zip(c,self.marginal))
        return self.cache[ck]

def evaluate(model, samples, names):
    sums = {m:[0.,0.] for m in names}; blocks = collections.defaultdict(lambda:{m:[0.,0] for m in names})
    for t,ctx,d in samples:
        block=blocks[t//STEP]
        for m in names:
            p=model.distribution(m,ctx); loss=-math.log(p[d]); brier=sum((v-(i==d))**2 for i,v in enumerate(p))
            sums[m][0]+=loss; sums[m][1]+=brier; block[m][0]+=loss; block[m][1]+=1
    n=len(samples)
    return {m:{'log_loss':sums[m][0]/n,'brier':sums[m][1]/n} for m in names}, dict(blocks)

def study(periods, bounds):
    if len(periods)!=3 or len(bounds)!=4 or any(b<=a for a,b in zip(bounds,bounds[1:])): raise ValueError('invalid chronological split')
    parts=[]; quality=[]
    for rows,a,b in zip(periods,bounds,bounds[1:]):
        samples=list(examples(rows,a,b)); coverage=len(rows)/(b-a)
        quality.append({'ticks':len(rows),'coverage':coverage,'examples':len(samples)})
        parts.append(samples)
    if any(q['examples']<MIN_ROWS or q['coverage']<MIN_COVERAGE for q in quality): return {'state':'INCONCLUSIVO - cobertura/amostra','quality':quality}
    train,valid,final=parts; model=Models(train)
    val,_=evaluate(model,valid,MODELS)
    # All models use identical targets. Select only on validation, never on final.
    selected=min(MODELS,key=lambda m:val[m]['log_loss'])
    names=tuple(dict.fromkeys(('uniforme','marginal',selected)))
    test,blocks=evaluate(model,final,names)
    ref='marginal'; delta=test[ref]['log_loss']-test[selected]['log_loss']
    valid_delta=val[ref]['log_loss']-val[selected]['log_loss']
    eligible=[b for b in blocks.values() if b[ref][1]>=MIN_ROWS]
    wins=sum(b[selected][0]<b[ref][0] for b in eligible)
    state='SEM GANHO CONTEXTUAL REPLICADO'
    if selected in CONTEXTUAL and valid_delta>0 and delta>0:
        state='GANHO DESCRITIVO - investigar' if len(eligible)>=MIN_BLOCKS and wins/len(eligible)>=.8 else 'GANHO INSTAVEL/AMOSTRA DE BLOCOS INSUFICIENTE'
    return {'state':state,'quality':quality,'selected_on_validation':selected,'validation':val,'final':test,'final_gain_vs_marginal':delta,'validation_gain_vs_marginal':valid_delta,'eligible_final_blocks':len(eligible),'positive_final_blocks':wins}

def from_db(db,end,days,symbols=SYMBOLS):
    if end%STEP or not 1<=days<=7: raise ValueError('invalid window')
    n=days*48; start=end-n*STEP; bounds=[start,start+int(n*.6)*STEP,start+int(n*.8)*STEP,end]
    return {'bounds':bounds,'markets':{s:study([list(read_rows(db,s,a,b)) for a,b in zip(bounds,bounds[1:])],bounds) for s in symbols}}

def controls(n=54000, seed=702):
    if not 54000<=n<=180000 or n%54000: raise ValueError('control length must be 54000,108000,162000')
    rng=random.Random(seed); bounds=[0,n*6//10,n*8//10,n]; out={}
    for mode in ('IID uniforme','IID com vies marginal','Dependencia artificial estavel','Dependencia que desaparece'):
        rows=[]; prev=rng.randrange(10)
        for t in range(n):
            if mode=='IID com vies marginal': d=0 if rng.random()<.35 else rng.randrange(10)
            elif mode=='Dependencia artificial estavel' or (mode=='Dependencia que desaparece' and t<bounds[2]): d=prev if rng.random()<.65 else rng.randrange(10)
            else: d=rng.randrange(10)
            rows.append((t,d));prev=d
        out[mode]=study([rows[a:b] for a,b in zip(bounds,bounds[1:])],bounds)
    return {'source':'FICTICIO - controles gerados', 'seed':seed,'total_ticks':n*len(out),'bounds':bounds,'markets':out}

WARNING='Comparação exploratória agregada. Não há teste de significância nem garantia de generalização. Blocos podem ser dependentes. Não reutilize o período final para ajustar modelos. Nenhuma cotação de contrato, sinal ou ordem é produzida.'
def render(r):
    esc=lambda x:html.escape(str(x)); f=lambda x:f'{x:.5f}'
    sections=[]
    for name,m in r['markets'].items():
        a=f'<section><h2>{esc(name)}</h2><p>{esc(m["state"])}</p><p>Ticks por período: '+ ' / '.join(f'{q["ticks"]:,}' for q in m['quality'])+'</p>'
        if 'final' in m:
            a+=f'<p>Selecionado na validação: <strong>{esc(m["selected_on_validation"])}</strong> · Ganho final vs marginal: {f(m["final_gain_vs_marginal"])} · Blocos positivos: {m["positive_final_blocks"]}/{m["eligible_final_blocks"]}</p><table><thead><tr><th>Modelo</th><th>Log-loss validação</th><th>Log-loss final</th><th>Brier final</th></tr></thead><tbody>'
            for k,v in m['validation'].items():
                t=m['final'].get(k);a+=f'<tr><td>{esc(k)}</td><td>{f(v["log_loss"])}</td><td>{f(t["log_loss"]) if t else "—"}</td><td>{f(t["brier"]) if t else "—"}</td></tr>'
            a+='</tbody></table>'
        sections.append(a+'</section>')
    return '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Synthetic Lab v1.2</title><style>body{font:16px system-ui;background:#101827;color:#e4edf8;margin:0;padding:20px}main{max-width:1000px;margin:auto}section{background:#182337;border:1px solid #344258;border-radius:12px;padding:16px;margin:16px 0;overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:9px;text-align:left;border-bottom:1px solid #344258}aside{color:#ffdb91}h2{font-size:20px}</style><main><h1>Synthetic Intelligence Lab v1.2</h1><aside>Origem: '+esc(r['source'])+' · '+esc(WARNING)+'</aside><p>Treino / validação / teste final em ordem temporal. Menor log-loss e Brier são melhores. Só o modelo escolhido e as referências são avaliados no teste final.</p>'+''.join(sections)+'</main></html>'

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',choices=['controls','demo','local','cloud'],default='controls');p.add_argument('--days',type=int,default=1);p.add_argument('--end',type=int);a=p.parse_args()
    if a.source=='controls': r=controls()
    else:
        if a.source=='cloud': db=D1()
        else:
            path=Path('demo.sqlite' if a.source=='demo' else 'market.sqlite')
            if not path.is_file(): p.error('Banco inexistente')
            db=Local(path)
        end=a.end if a.end is not None else (int(time.time())-90)//STEP*STEP
        r=from_db(db,end,a.days);r['source']='FICTICIO' if a.source=='demo' else 'API PUBLICA - origem declarada pelo coletor'
    r['warning']=WARNING
    Path('learning.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));Path('learning.html').write_text(render(r))
    for name,m in r['markets'].items(): print(name,m['state'],m.get('selected_on_validation'),m.get('final_gain_vs_marginal'))
if __name__=='__main__':main()
