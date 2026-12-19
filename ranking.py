"""Descriptive ranking by replicated evidence, never a trading signal."""
import math

def rank(report):
    out=[]
    for market in report['markets']:
        periods=market['periods']
        for i,t in enumerate(periods[0]['tests']):
            trio=[p['tests'][i] for p in periods]
            ps=[x['p_adjusted'] for x in trio]
            effects=[x['effect'] for x in trio]
            state=next(c['state'] for c in report['conclusions'] if c['symbol']==market['symbol'] and c['test']==t['test'])
            out.append(dict(symbol=market['symbol'],test=t['test'],state=state,worst_adjusted_p=None if any(p is None for p in ps) else max(ps),minimum_absolute_effect=None if any(e is None for e in effects) else min(map(abs,effects))))
    return sorted(out,key=lambda x:(not x['state'].startswith('ANOMALIA REPLICADA'),x['worst_adjusted_p'] is None,x['worst_adjusted_p'] if x['worst_adjusted_p'] is not None else math.inf,x['symbol'],x['test']))
