"""Offline data-quality diagnostics; no trading or individual predictions."""
import argparse, json, random, math
from collections import Counter

def inspect(rows, start, end):
    if end<=start: raise ValueError('invalid window')
    counts=Counter(); gaps=0; missing=0; longest=0; prev=start-1; n=0
    for t,d in rows:
        if type(t) is not int or type(d) is not int or not 0<=d<=9 or not start<=t<end or t<=prev: raise ValueError('invalid tick')
        gap=t-prev-1
        if gap: gaps+=1; missing+=gap; longest=max(longest,gap)
        counts[d]+=1; n+=1; prev=t
    gap=end-prev-1
    if gap: gaps+=1; missing+=gap; longest=max(longest,gap)
    entropy=-sum((c/n)*math.log2(c/n) for c in counts.values()) if n else None
    return dict(ticks=n,coverage=n/(end-start),missing=missing,gaps=gaps,longest_gap=longest,entropy_bits=entropy,counts=[counts[i] for i in range(10)])

def demo():
    rng=random.Random(808); rows=[(i,rng.randrange(10)) for i in range(86400)]
    return {'source':'FICTICIO','complete':inspect(rows,0,86400),'interrupted':inspect([r for r in rows if not 10000<=r[0]<11000],0,86400),'warning':'Entropia marginal nao demonstra independencia ou previsibilidade.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--source',choices=['controls','demo','local','cloud'],default='controls'); p.add_argument('--days',type=int,default=1); p.add_argument('--end',type=int); a=p.parse_args()
    if a.source=='controls': result=demo()
    else:
        import time
        from collector import Local,D1,STEP,SYMBOLS
        from research import read_rows
        end=a.end or int(time.time())//STEP*STEP
        if end%STEP or not 1<=a.days<=7: raise ValueError('invalid window')
        start=end-a.days*86400
        db=D1() if a.source=='cloud' else Local('demo.sqlite' if a.source=='demo' else 'market.sqlite')
        result={'source':a.source,'start':start,'end':end,'markets':{s:inspect(read_rows(db,s,start,end),start,end) for s in SYMBOLS}}
    print(json.dumps(result,indent=2))
