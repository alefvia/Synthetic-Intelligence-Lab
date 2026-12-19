"""Decision Lab: aggregate evidence, no signals, no orders, no contract settlement."""
import argparse
import json
import os
import re
import time
from collections import Counter
from pathlib import Path
from collector import D1, SYMBOLS, STEP

SOURCE="API PUBLICA D1 - origem declarada, nao atestada"
STUDY_SOURCE="API PUBLICA - SOMENTE PESQUISA"
AUDIT_TABLE="""CREATE TABLE IF NOT EXISTS decision_audit_v14 (
 id INTEGER PRIMARY KEY CHECK(id=1), window_end INTEGER NOT NULL, payload TEXT NOT NULL)"""
STATES=("INCONCLUSIVO","SEM EVIDENCIA REPLICADA","ANOMALIA REPLICADA - investigar")
MODELS=("INCONCLUSIVO - cobertura/amostra","SEM GANHO CONTEXTUAL REPLICADO",
        "GANHO DESCRITIVO - investigar","GANHO INSTAVEL/AMOSTRA DE BLOCOS INSUFICIENTE")
LABELS=("Desenvolvimento","Validação","Teste final")
WINDOW=86400
MAX_STALE=26*3600

def integer(x,low=0,high=10**10):
    if type(x) is not int or not low<=x<=high: raise ValueError("Invalid integer")
    return x

def epoch(x):
    return integer(x,1,4102444800)

def bounds(end):
    epoch(end)
    if end%STEP: raise ValueError("Unaligned window")
    return (end-WINDOW,end-WINDOW+28*STEP,end-WINDOW+38*STEP,end)

def coverage(count,length):
    integer(count,0,length)
    return count*10000//length

def quality_gate(parts):
    return len(parts)==3 and all(p["ticks"]>=1000 and p["ticks"]*100>=p["expected"]*95 for p in parts)

def phases(db,end):
    cut=bounds(end)
    rows=db.query("SELECT symbol,start,n,missing FROM blocks WHERE start>=? AND start<?",(cut[0],end))
    counts={s:[0,0,0] for s in SYMBOLS}; seen=set()
    for r in rows:
        s=r["symbol"]
        if s not in counts: continue
        t=integer(r["start"],cut[0],end-1)
        n=integer(r["n"],0,STEP); missing=integer(r["missing"],0,STEP)
        if t%STEP or n+missing!=STEP or (s,t) in seen: raise ValueError("Invalid stored block")
        seen.add((s,t))
        i=next(i for i in range(3) if cut[i]<=t<cut[i+1])
        counts[s][i]+=n
    return {s:[dict(label=LABELS[i],ticks=n,expected=cut[i+1]-cut[i],
                    coverage_bp=coverage(n,cut[i+1]-cut[i])) for i,n in enumerate(ns)] for s,ns in counts.items()}

def audit_snapshot(report,run_id):
    if report.get("source")!=SOURCE or report.get("version")!="1.2":
        raise ValueError("Only actual cloud audit snapshots allowed")
    if not re.fullmatch(r"[0-9]+",str(run_id)): raise ValueError("Invalid run ID")
    end=epoch(report["end"]); cut=bounds(end)
    if report["start"]!=cut[0] or report["audit"]["cutpoints"]!=list(cut) or report["audit"]["planned_tests"]!=600:
        raise ValueError("Unexpected audit window")
    if len(report["audit"]["markets"])!=5 or {m["symbol"] for m in report["audit"]["markets"]}!=set(SYMBOLS):
        raise ValueError("Invalid audit markets")
    rows=[]
    for m in report["audit"]["markets"]:
        symbol=m["symbol"]; periods=m["periods"]
        if len(periods)!=3: raise ValueError("Invalid audit periods")
        ps=[]
        for i,p in enumerate(periods):
            if p["start"]!=cut[i] or p["end"]!=cut[i+1] or len(p["tests"])!=40:
                raise ValueError("Invalid audit period")
            n=integer(p["n"],0,cut[i+1]-cut[i])
            ps.append(dict(label=LABELS[i],ticks=n,expected=cut[i+1]-cut[i],coverage_bp=coverage(n,cut[i+1]-cut[i])))
        states=Counter(c["state"] for c in report["audit"]["conclusions"] if c["symbol"]==symbol)
        if sum(states.values())!=40 or any(k not in STATES for k in states): raise ValueError("Invalid hypotheses")
        model=report["models"]["markets"][symbol]["state"]
        if model not in MODELS: raise ValueError("Invalid model diagnostic")
        computed=sum(t.get("p_adjusted") is not None for p in periods for t in p["tests"])
        if not quality_gate(ps) and (states[STATES[2]] or model==MODELS[2]):
            raise ValueError("Claim inconsistent with coverage")
        from ranking import rank
        ranked=[dict(test=r['test'],state=r['state'],p=r['worst_adjusted_p']) for r in rank(report['audit']) if r['symbol']==symbol]
        parity=[sum(p["frequencies"][::2]) for p in periods]
        rows.append(dict(symbol=symbol,periods=ps,computed=computed,ranked=ranked,even=parity,
                         inconclusive=states[STATES[0]],no_evidence=states[STATES[1]],anomalies=states[STATES[2]],model=model))
    return dict(source=SOURCE,end=end,run_id=str(run_id),markets=rows)

def save_audit(db,snapshot):
    db.query(AUDIT_TABLE)
    # One aggregate snapshot only, newest window wins. No raw data and no extra history.
    db.query("""INSERT INTO decision_audit_v14(id,window_end,payload) VALUES(1,?,?)
        ON CONFLICT(id) DO UPDATE SET window_end=excluded.window_end,payload=excluded.payload
        WHERE excluded.window_end>=decision_audit_v14.window_end""",
        (snapshot["end"],json.dumps(snapshot,ensure_ascii=False,separators=(",",":"))))

def load_audit(db):
    db.query(AUDIT_TABLE)
    rows=db.query("SELECT payload FROM decision_audit_v14 WHERE id=1")
    return json.loads(rows[0]["payload"]) if rows else None

def quote_summary(db,now):
    from market_study import SCHEMA
    db.query(SCHEMA)
    # A rolling 24h sample, by market. No raw quote, price or parity direction leaves D1.
    rows=db.query("""SELECT symbol, COUNT(*) AS n,
      COALESCE(SUM(CASE WHEN outcome IS NOT NULL THEN 1 ELSE 0 END),0) AS matched,
      COUNT(DISTINCT CASE WHEN outcome IS NOT NULL THEN target ELSE NULL END) AS targets,
      COALESCE(SUM(cost_micro),0) AS cost, COALESCE(SUM(payout_micro),0) AS payout
      FROM study_quotes_v13 WHERE batch>=? AND observed>=? AND observed<=? GROUP BY symbol""",
      ((now-WINDOW)//STEP*STEP,now-WINDOW,now))
    out={}
    for r in rows:
        s=r["symbol"]
        if s not in SYMBOLS or s in out: raise ValueError("Invalid quote market")
        n=integer(r["n"],1,100)
        matched=integer(r["matched"],0,n); targets=integer(r["targets"],0,matched)
        cost=integer(r["cost"],1); payout=integer(r["payout"],cost+1)
        out[s]=dict(quotes=n,matched=matched,targets=targets,
                    neutral_bp=round((payout-2*cost)*5000/cost),
                    break_even_bp=round(10000*cost/payout))
    return {s:out.get(s,dict(quotes=0,matched=0,targets=0,neutral_bp=None,break_even_bp=None)) for s in SYMBOLS}

def state(parts,audit,audit_age,quotes):
    if not quality_gate(parts): return "DADOS_INSUFICIENTES"
    if audit is None or audit_age is None or not 0<=audit_age<=MAX_STALE: return "AUDITORIA_PENDENTE"
    if not quality_gate(audit["periods"]): return "AUDITORIA_INCONCLUSIVA"
    if audit["anomalies"] or audit["model"]==MODELS[2]: return "INVESTIGAR_EVIDENCIA"
    if audit["inconclusive"]==40: return "AUDITORIA_INCONCLUSIVA"
    return "SEM_VANTAGEM_DEMONSTRADA"

def history(db,now):
    from market_study import SCHEMA
    db.query(SCHEMA)
    rows=db.query("""SELECT symbol,kind,CAST((observed-10800)/86400 AS INTEGER) AS day,
        COUNT(*) AS n, SUM(outcome) AS hits,SUM(cost_micro) AS cost,
        SUM(payout_micro) AS payout,SUM(outcome*payout_micro-cost_micro) AS net
        FROM study_quotes_v13 WHERE observed>=? AND observed<=? AND target<=?
        AND outcome IN (0,1) GROUP BY symbol,kind,day ORDER BY day,kind""",
        (((now-10800)//86400-6)*86400+10800, now, now))
    out={s:[] for s in SYMBOLS}
    for row in rows:
        if row["symbol"] in out:
            out[row["symbol"]].append({k:row[k] for k in ("day","kind","n","hits","cost","payout","net")})
    return out

def decision(db,end,now):
    parts=phases(db,end)
    quotes=quote_summary(db,now)
    series=history(db,now)
    snap=load_audit(db)
    age=None if snap is None else now-snap["end"]
    rows=[]
    for s in SYMBOLS:
        a=None if snap is None else next((m for m in snap["markets"] if m["symbol"]==s),None)
        rows.append(dict(symbol=s,periods=parts[s],quotes=quotes[s],audit=a,history=series[s],
                         state=state(parts[s],a,age,quotes[s])))
    return dict(version="1.4",source=STUDY_SOURCE,generated=now,window_end=end,
                audit_end=None if snap is None else snap["end"],audit_run=None if snap is None else snap["run_id"],markets=rows)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("record-audit","snapshot"))
    p.add_argument("--report",type=Path,default=Path("output/report.json"))
    p.add_argument("--status",type=Path,default=Path("status.json"))
    p.add_argument("--out",type=Path,default=Path("decision_status.json"))
    p.add_argument("--run-id",default=os.getenv("GITHUB_RUN_ID",""))
    a=p.parse_args()
    if a.mode=="record-audit":
        snap=audit_snapshot(json.loads(a.report.read_text()),a.run_id)
        save_audit(D1(),snap)
        print(json.dumps({"recorded":True,"end":snap["end"],"computed":sum(m["computed"] for m in snap["markets"]),"markets":len(snap["markets"])}))
    else:
        try:
            s=json.loads(a.status.read_text())
            if s.get("source")!="API PUBLICA - coleta historica" or s.get("errors")!=[]: raise ValueError("Invalid status")
            print("Gerando agregados de decisão de pesquisa")
            db=D1()
            end=s["end_utc_epoch"]
            snap=load_audit(db)
            if snap is None or end-snap["end"]>=WINDOW or (end>snap["end"] and
                    any(not quality_gate(m["periods"]) for m in snap["markets"]) and
                    all(quality_gate(p) for p in phases(db,end).values())):
                from pipeline import run
                snap=audit_snapshot(run(db,end,1,SOURCE),a.run_id)
                save_audit(db,snap)
            r=decision(db,end,int(time.time()))
            a.out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
            print(json.dumps({"state_counts":dict(Counter(m["state"] for m in r["markets"])),"quotes":sum(m["quotes"]["quotes"] for m in r["markets"]),"matched":sum(m["quotes"]["matched"] for m in r["markets"]),"audit_end":r["audit_end"]}))
        except Exception as e:
            # Failure must not invalidate or falsify the historical collection.
            a.out.write_text(json.dumps({"version":"1.4","source":STUDY_SOURCE,"state":"BLOQUEADO","error_type":type(e).__name__}),encoding="utf-8")
            print("Pesquisa de decisão bloqueada:",type(e).__name__)

if __name__=="__main__":
    main()

