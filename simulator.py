"""Offline mathematical risk sandbox. Fictional IID trials, no market or order integration."""
import argparse, json, math, random, statistics, html
from pathlib import Path

def simulate(p=.5, payout=.8, trials=100, paths=2000, seed=42, initial=100):
    if not (0<=p<=1 and 0<=payout<=10 and 1<=trials<=2000 and 1<=paths<=10000 and 1<=initial<=100000 and trials*paths<=5_000_000):
        raise ValueError('Parâmetros fora dos limites')
    rng=random.Random(seed); finals=[]; drawdowns=[]; depleted=0
    for _ in range(paths):
        balance=peak=initial; dd=0.; stopped=False
        for _ in range(trials):
            if balance<1-1e-9: stopped=True; break
            balance+=payout if rng.random()<p else -1
            peak=max(peak,balance); dd=max(dd,peak-balance)
        if stopped or balance<1-1e-9: depleted+=1
        finals.append(balance-initial); drawdowns.append(dd)
    def quantile(a,q):
        a=sorted(a); i=(len(a)-1)*q; lo=int(i); hi=math.ceil(i); return a[lo]+(a[hi]-a[lo])*(i-lo)
    return dict(source='FICTICIO IID',p=p,payout=payout,trials=trials,paths=paths,seed=seed,initial=initial,
        expectation_per_trial=p*payout-(1-p),break_even=1/(1+payout),
        mean_net=statistics.mean(finals),median_net=statistics.median(finals),q05=quantile(finals,.05),q95=quantile(finals,.95),
        negative_fraction=sum(x< -1e-9 for x in finals)/paths,depleted_fraction=depleted/paths,
        median_drawdown=statistics.median(drawdowns),p95_drawdown=quantile(drawdowns,.95),
        warning='Probabilidade e retorno são parâmetros fictícios, não estimativas de mercado. Unidade fixa; sem progressão. Encerramento quando saldo < 1. Não prevê resultados reais.')

def scenarios():
    return [simulate(p=.5,payout=r) for r in (.5,.8,1.)]

def main():
    a=argparse.ArgumentParser();a.add_argument('--probability',type=float,default=.5);a.add_argument('--payout',type=float,default=.8);a.add_argument('--trials',type=int,default=100);a.add_argument('--paths',type=int,default=2000);a.add_argument('--seed',type=int,default=42);a.add_argument('--initial',type=int,default=100);p=a.parse_args()
    r=simulate(p.probability,p.payout,p.trials,p.paths,p.seed,p.initial);Path('simulation.json').write_text(json.dumps(r,indent=2,ensure_ascii=False));print(json.dumps(r,indent=2,ensure_ascii=False))
if __name__=='__main__': main()
