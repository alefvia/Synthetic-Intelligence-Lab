"""Independent synthetic controls for the existing exploratory auditor."""
import argparse, collections, json, random
from pathlib import Path
from research import analyze, holm, conclusion

def experiment(reps=30,n=5000,seed=123):
    if not 1<=reps<=100 or not 1000<=n<=20000: raise ValueError('invalid limits')
    rng=random.Random(seed); totals={}
    for mode in ('uniforme','vies_artificial','dependencia_artificial'):
        detected=collections.Counter(); any_count=0
        for _ in range(reps):
            alltests=[]; periods=[]
            for period in range(3):
                if mode=='uniforme': ds=[rng.randrange(10) for i in range(n)]
                elif mode=='vies_artificial': ds=[0 if rng.random()<.35 else rng.randrange(10) for i in range(n)]
                else: ds=[d for i in range((n+1)//2) for d in [rng.randrange(10)] for j in range(2)][:n]
                a=analyze(enumerate(ds),0,n); periods.append(a['tests']); alltests.extend(a['tests'])
            holm(alltests); found=[]
            for i,t in enumerate(periods[0]):
                trio=[p[i] for p in periods]
                if conclusion(trio,i).startswith('ANOMALIA REPLICADA'):
                    found.append(t['test']);detected[t['test']]+=1
            any_count+=bool(found)
        totals[mode]={'replications':reps,'replications_with_detection':any_count,'detections_by_test':dict(detected)}
    return {'source':'FICTICIO','seed':seed,'ticks_per_period':n,'tests_per_replication':120,'periods_per_replication':3,'total_ticks':3*3*reps*n,'results':totals,'warning':'Controles sintéticos de um mercado por repetição. Não estimam taxas de erro reais da fonte; dependência pode invalidar p-valores marginais.'}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--reps',type=int,default=30);a.add_argument('--n',type=int,default=5000);p=a.parse_args();r=experiment(p.reps,p.n);Path('validation.json').write_text(json.dumps(r,indent=2,ensure_ascii=False));print(json.dumps(r,indent=2,ensure_ascii=False))
