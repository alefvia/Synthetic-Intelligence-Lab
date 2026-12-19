"""Whitelisted mobile-friendly presentation for Decision Lab."""
import re
from datetime import datetime, timezone, timedelta
from decision import SYMBOLS, LABELS, STATES, MODELS, STUDY_SOURCE, bounds, epoch, integer, coverage, state, quality_gate

START="<!-- DECISION_BEGIN -->"
END="<!-- DECISION_END -->"
REPO="https://github.com/alefvia/Synthetic-Intelligence-Lab"
LABEL={
 "DADOS_INSUFICIENTES":"Dados insuficientes",
 "AUDITORIA_PENDENTE":"Auditoria pendente ou desatualizada",
 "AUDITORIA_INCONCLUSIVA":"Auditoria inconclusiva",
 "INVESTIGAR_EVIDENCIA":"Evidência exploratória — investigar",
 "SEM_VANTAGEM_DEMONSTRADA":"Sem vantagem demonstrada",
}
MODEL_LABEL={MODELS[0]:"Amostra insuficiente",MODELS[1]:"Sem ganho contextual replicado",MODELS[2]:"Ganho descritivo — investigar",MODELS[3]:"Ganho instável ou amostra insuficiente"}

def clean_periods(rows,end):
    cut=bounds(end)
    if not isinstance(rows,list) or len(rows)!=3: raise ValueError("Invalid periods")
    out=[]
    for i,p in enumerate(rows):
        expected=cut[i+1]-cut[i]
        if p["label"]!=LABELS[i] or p["expected"]!=expected: raise ValueError("Invalid period")
        ticks=integer(p["ticks"],0,expected); bp=coverage(ticks,expected)
        if p["coverage_bp"]!=bp: raise ValueError("Invalid coverage")
        out.append(dict(label=LABELS[i],ticks=ticks,expected=expected,coverage_bp=bp))
    return out

def clean_quote(q):
    n=integer(q["quotes"],0,100); matched=integer(q["matched"],0,n); targets=integer(q["targets"],0,matched)
    ref,be=q["neutral_bp"],q["break_even_bp"]
    if n==0:
        if ref is not None or be is not None: raise ValueError("Quote data missing")
    else:
        integer(ref,-10000,10**7); integer(be,0,10000)
    return dict(quotes=n,matched=matched,targets=targets,neutral_bp=ref,break_even_bp=be)

def clean_audit(a,symbol,end):
    if a["symbol"]!=symbol or a["model"] not in MODELS: raise ValueError("Invalid audit symbol/model")
    periods=clean_periods(a["periods"],end)
    computed=integer(a["computed"],0,120)
    x,y,z=(integer(a[k],0,40) for k in ("inconclusive","no_evidence","anomalies"))
    if x+y+z!=40 or (not quality_gate(periods) and (z or a["model"]==MODELS[2])):
        raise ValueError("Invalid audit states")
    from research import analyze
    names={t["test"] for t in analyze([],0,1800)["tests"]}
    ranked=a["ranked"]
    if len(ranked)!=40 or {r["test"] for r in ranked}!=names: raise ValueError("Invalid tests")
    if [sum(r["state"]==k for r in ranked) for k in STATES]!=[x,y,z]: raise ValueError("Invalid counts")
    for r in ranked:
        v=r["p"]
        if (v is None)!=(r["state"]==STATES[0]) or (v is not None and (type(v) not in (float,int) or not 0<=v<=1)):
            raise ValueError("Invalid p")
        if r["state"]==STATES[2] and v>0.05: raise ValueError("Inconsistent p")
    if computed<3*(40-x) or len(a["even"])!=3: raise ValueError("Inconsistent tests")
    even=[integer(n,0,p["ticks"]) for n,p in zip(a["even"],periods)]
    return dict(symbol=symbol,periods=periods,computed=computed,ranked=[{k:r[k] for k in ("test","p","state")} for r in ranked],even=even,inconclusive=x,no_evidence=y,anomalies=z,model=a["model"])

def clean_history(rows,now):
    day=(now-10800)//86400
    if not isinstance(rows,list) or len(rows)>14: raise ValueError("Invalid history")
    result=[]; seen=set()
    for r in rows:
        d=integer(r["day"],day-6,day)
        k=r["kind"]
        if k not in ("DIGITEVEN","DIGITODD") or (d,k) in seen: raise ValueError("Invalid group")
        seen.add((d,k))
        n=integer(r["n"],1,50)
        hits=integer(r["hits"],0,n)
        c=integer(r["cost"],1,50*10**9)
        p=integer(r["payout"],c+1,50*10**9)
        net=integer(r["net"],-c,p-c)
        if (hits==0 and net!=-c) or (hits==n and net!=p-c): raise ValueError("Invalid result")
        result.append(dict(day=d,kind=k,n=n,hits=hits,cost=c,payout=p,net=net))
    return result

def sanitize(data):
    if data.get("version")!="1.4" or data.get("source")!=STUDY_SOURCE: raise ValueError("Invalid source")
    if data.get("state")=="BLOQUEADO": return {"version":"1.4","source":STUDY_SOURCE,"state":"BLOQUEADO"}
    now=epoch(data["generated"]); end=epoch(data["window_end"]); bounds(end)
    if not 0<=now-end<=7*86400: raise ValueError("Invalid window clock")
    audit_end=data["audit_end"]; audit_run=data["audit_run"]
    if audit_end is None:
        if audit_run is not None: raise ValueError("Unexpected audit run")
    else:
        epoch(audit_end); bounds(audit_end)
        if audit_end>now or not isinstance(audit_run,str) or not re.fullmatch(r"[0-9]+",audit_run): raise ValueError("Invalid audit evidence")
    markets=data["markets"]
    if len(markets)!=5 or {m["symbol"] for m in markets}!=set(SYMBOLS): raise ValueError("Invalid market set")
    clean=[]
    for m in markets:
        s=m["symbol"]; periods=clean_periods(m["periods"],end); quote=clean_quote(m["quotes"])
        raw=m["audit"]
        if (audit_end is None)!=(raw is None): raise ValueError("Incomplete audit")
        a=None if raw is None else clean_audit(raw,s,audit_end)
        status=state(periods,a,None if audit_end is None else now-audit_end,quote)
        if status!=m["state"]: raise ValueError("Inconsistent research status")
        clean.append(dict(symbol=s,periods=periods,quotes=quote,audit=a,state=status,history=clean_history(m["history"],now)))
    return dict(version="1.4",source=STUDY_SOURCE,generated=now,window_end=end,audit_end=audit_end,audit_run=audit_run,markets=sorted(clean,key=lambda m:SYMBOLS.index(m["symbol"])))


def render(template,data):
    import json
    if template.count(START)!=1 or template.count(END)!=1 or template.index(START)>=template.index(END):
        raise ValueError("Invalid decision anchors")
    value=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
    return template.split(START)[0]+START+'<script id="decision-data" type="application/json">'+value+'</script>'+END+template.split(END)[1]
