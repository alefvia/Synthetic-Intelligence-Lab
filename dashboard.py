"""Local integrated static report; no external requests."""
import argparse, html, json, collections
from pathlib import Path
from ranking import rank
from research import audit
from collector import Local, SCHEMA, SYMBOLS, STEP, fixture, save
from learning import controls
from simulator import scenarios

def render(r, models, risk):
    e=lambda x:html.escape(str(x)); rows=rank(r); counts=collections.Counter(x['state'] for x in rows)
    out=['<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Synthetic Intelligence Lab</title><style>body{background:#101827;color:#e4edf8;font:16px system-ui;margin:24px}main{max-width:1100px;margin:auto}section{background:#182337;padding:18px;margin:16px 0;border-radius:12px;overflow:auto}table{width:100%;border-collapse:collapse;font-size:13px}td,th{text-align:left;padding:8px;border-bottom:1px solid #43516a}small{color:#ffdb91}</style><main><h1>Synthetic Intelligence Lab v1.1</h1><small>Pesquisa exclusivamente fictícia. Não é previsão ou recomendação financeira.</small>']
    out.append('<section><h2>Auditoria</h2><p>'+e(r['source'])+' · '+str(r['planned_tests'])+' testes planejados</p>')
    for k,v in counts.items():out.append(f'<p>{e(k)}: {v}</p>')
    out.append('<table><tr><th>Mercado</th><th>Hipótese</th><th>Estado</th><th>Maior p ajustado</th></tr>')
    for x in rows:out.append('<tr>'+''.join('<td>'+e(x[k])+'</td>' for k in ('symbol','test','state','worst_adjusted_p'))+'</tr>')
    out.append('</table></section><section><h2>Controles de aprendizado</h2>')
    for k,v in models['markets'].items():out.append(f'<p>{e(k)}: {e(v["state"])}</p>')
    out.append('</section><section><h2>Simulação IID fictícia</h2>')
    for x in risk:out.append(f'<p>Retorno unitário fictício {x["payout"]}: expectativa {x["expectation_per_trial"]:.3f}; fração de trajetórias negativas {x["negative_fraction"]:.1%}</p>')
    return ''.join(out)+'</section></main></html>'

def main():
    db=Local(':memory:');db.query(SCHEMA);end=48*STEP
    for s in SYMBOLS:
        for t in range(0,end,STEP):save(db,s,t,fixture(s,t))
    r=audit(db,end,1,'FICTICIO');m=controls();risk=scenarios()
    Path('dashboard.html').write_text(render(r,m,risk));Path('dashboard_summary.json').write_text(json.dumps({'source':'FICTICIO','hypotheses':len(rank(r)),'planned_tests':r['planned_tests'],'states':dict(collections.Counter(x['state'] for x in rank(r)))},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
