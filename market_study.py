"""V1.3: public catalogue and quote research. No login, buy, sell or trade.
The prospective parity experiment is an educational proxy, NOT contract settlement.
"""
import argparse
import json
import os
import re
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from collector import D1, Local, URL, SYMBOLS, STEP, unpack

PARITY = ("DIGITEVEN", "DIGITODD")
DIGITAL = frozenset((*PARITY, "DIGITMATCH", "DIGITDIFF", "DIGITOVER", "DIGITUNDER",
                     "CALL", "PUT", "HIGHER", "LOWER", "ONETOUCH", "NOTOUCH",
                     "EXPIRYRANGE", "EXPIRYMISS", "RANGE", "UPORDOWN"))
FAMILIES = ("Volatility 1s", "Skew Step", "Range Break", "Drift Switching", "Boom", "Crash", "Step")
CAP_QUOTES = 30000
MICRO = Decimal(1000000)
SCHEMA = """CREATE TABLE IF NOT EXISTS study_quotes_v13 (
 batch INTEGER NOT NULL, symbol TEXT NOT NULL, kind TEXT NOT NULL,
 observed INTEGER NOT NULL, spot_epoch INTEGER NOT NULL, spot TEXT NOT NULL,
 target INTEGER NOT NULL, cost_micro INTEGER NOT NULL, payout_micro INTEGER NOT NULL,
 outcome INTEGER, PRIMARY KEY(batch,symbol,kind))"""
SYMBOL_RE = re.compile(r"[A-Za-z0-9_]{2,30}")

class PublicError(RuntimeError):
    pass

def _num(x):
    try:
        if isinstance(x, bool): raise ValueError("Boolean quantity")
        d = Decimal(str(x))
        if not d.is_finite(): raise ValueError("Nonfinite quantity")
        return d
    except (InvalidOperation, TypeError):
        raise ValueError("Invalid quantity") from None

def _integer(x):
    d = _num(x)
    if d != d.to_integral_value(): raise ValueError("Invalid integer")
    return int(d)

def _money(x):
    d = _num(x) * MICRO
    if not 0 < d <= 1000 * MICRO or d != d.to_integral_value():
        raise ValueError("Invalid quote amount")
    return int(d)

def _symbol(s):
    if not isinstance(s,str) or not SYMBOL_RE.fullmatch(s): raise ValueError("Invalid symbol")
    return s

class PublicAPI:
    """Only these three fixed read-only request shapes are permitted."""
    def __init__(self, connect=None):
        if connect is None:
            import websocket
            connect=websocket.create_connection
        self.connect=connect
    def _rpc(self, request, response_type):
        allowed={"active_symbols": {"active_symbols"}, "contracts_for": {"contracts_for"},
                 "proposal": {"proposal","amount","basis","currency","contract_type","duration","duration_unit","underlying_symbol"}}
        if response_type not in allowed or set(request) != allowed[response_type]:
            raise ValueError("Request not permitted")
        payload=dict(request,req_id=1)
        ws=self.connect(URL,timeout=5)
        try:
            ws.send(json.dumps(payload))
            raw=ws.recv()
            if not isinstance(raw,str) or len(raw)>2_000_000: raise ValueError("Unexpected response size")
            msg=json.loads(raw,parse_float=Decimal)
            if not isinstance(msg,dict): raise ValueError("Invalid response")
            if msg.get("error"):
                code=str(msg["error"].get("code","Unknown"))
                raise PublicError(code if re.fullmatch(r"[A-Za-z0-9_]{1,80}",code) else "Unknown")
            if msg.get("msg_type") != response_type or msg.get("req_id",(msg.get("echo_req") or {}).get("req_id"))!=1:
                raise ValueError("Unexpected response")
            return msg[response_type]
        finally:
            ws.close()
    def symbols(self):
        return self._rpc({"active_symbols":"brief"},"active_symbols")
    def contracts(self,symbol):
        return self._rpc({"contracts_for":_symbol(symbol)},"contracts_for")
    def quote(self,symbol,kind):
        if symbol not in SYMBOLS or kind not in PARITY: raise ValueError("Unsupported experiment")
        # A nominal USD 1 proposal is metadata only; no order ID is retained.
        return self._rpc({"proposal":1,"amount":1,"basis":"stake","currency":"USD",
                         "contract_type":kind,"duration":1,"duration_unit":"t","underlying_symbol":symbol},"proposal")

def catalogue(raw):
    if not isinstance(raw,list): raise ValueError("Invalid catalogue")
    rows={}
    for x in raw:
        if not isinstance(x,dict): continue
        sym=x.get("underlying_symbol",x.get("symbol"))
        name=x.get("underlying_symbol_name",x.get("display_name",""))
        if isinstance(sym,str) and SYMBOL_RE.fullmatch(sym) and isinstance(name,str) and len(name)<=100:
            rows[sym]=name
    chosen=[(s,"Volatility 1s") for s in SYMBOLS if s in rows]
    rules={
        "Skew Step": r"skew.*step",
        "Range Break": r"range.*break",
        "Drift Switching": r"drift.*switch",
        "Boom":r"^boom\b",
        "Crash":r"^crash\b",
        "Step":r"^step\b",
    }
    for family,pattern in rules.items():
        candidates=sorted(s for s,name in rows.items() if re.search(pattern,name,re.I) and s not in {x[0] for x in chosen})
        if candidates: chosen.append((candidates[0],family))
    return chosen

def types_available(raw):
    if not isinstance(raw,dict) or not isinstance(raw.get("available"),list):
        raise ValueError("Invalid contract catalogue")
    return {c["contract_type"] for c in raw["available"] if isinstance(c,dict)
            and isinstance(c.get("contract_type"),str) and re.fullmatch(r"[A-Z0-9_]{1,50}",c["contract_type"])}

def observation(symbol,kind,batch,received,p):
    if symbol not in SYMBOLS or kind not in PARITY: raise ValueError("Unsupported observation")
    if type(batch) is not int or batch%STEP or type(received) is not int: raise ValueError("Invalid clock")
    sp=_integer(p["spot_time"])
    spot=_num(p["spot"])
    cost,payout=_money(p["ask_price"]),_money(p["payout"])
    if not received-15<=sp<=received+1 or spot<=0 or payout<=cost:
        raise ValueError("Stale or inconsistent quote")
    # Target is at least one full second after receipt, NOT the claimed contract expiry.
    return dict(batch=batch,symbol=symbol,kind=kind,observed=received,spot_epoch=sp,
                spot=format(spot,"f"),target=received+2,cost_micro=cost,payout_micro=payout)

def insert(db,q):
    db.query("INSERT OR IGNORE INTO study_quotes_v13 (batch,symbol,kind,observed,spot_epoch,spot,target,cost_micro,payout_micro) VALUES (?,?,?,?,?,?,?,?,?)",
             tuple(q[x] for x in ("batch","symbol","kind","observed","spot_epoch","spot","target","cost_micro","payout_micro")))

def resolve(q,rows):
    """Return 1/0 for a strictly prospective parity observation, or None for a gap.
    Prices never select a direction; both parity categories are fixed observations.
    """
    if q["kind"] not in PARITY or not q["spot_epoch"]<=q["observed"]+1<q["target"]:
        return None
    if q["target"]-q["spot_epoch"]>17: return None
    try:
        data=dict(rows)
        if any(t not in data for t in range(q["spot_epoch"],q["target"]+1)): return None
        if _num(data[q["spot_epoch"]])!=_num(q["spot"]): return None
        value=data[q["target"]]
        if not isinstance(value,str) or not re.fullmatch(r"-?\d+(?:\.\d{1,12})?",value): return None
        even=int(value[-1])%2==0
        return int(even==(q["kind"]=="DIGITEVEN"))
    except (ValueError,TypeError,KeyError):
        return None

def settle(db,now):
    # Existing tick data is read only; at most the most recent 80 unresolved snapshots.
    pending=db.query("SELECT * FROM study_quotes_v13 WHERE outcome IS NULL AND target <= ? AND target >= ? ORDER BY target DESC LIMIT 80",(now-90,now-86400))
    cache={}
    resolved=0
    for q in pending:
        rows=[]
        for start in sorted({q["spot_epoch"]//STEP*STEP,q["target"]//STEP*STEP}):
            key=(q["symbol"],start)
            if key not in cache:
                got=db.query("SELECT payload,sha FROM blocks WHERE symbol=? AND start=?",key)
                cache[key]=unpack(got[0]["payload"],got[0]["sha"]) if got else []
            rows.extend(cache[key])
        result=resolve(q,rows)
        if result is not None:
            db.query("UPDATE study_quotes_v13 SET outcome=? WHERE batch=? AND symbol=? AND kind=? AND outcome IS NULL",
                     (result,q["batch"],q["symbol"],q["kind"]))
            resolved+=1
    return resolved

def totals(db):
    row=db.query("""SELECT COUNT(*) AS quotes, COALESCE(SUM(CASE WHEN outcome IS NOT NULL THEN 1 ELSE 0 END),0) AS matched,
      COALESCE(SUM(CASE WHEN outcome=1 THEN 1 ELSE 0 END),0) AS wins,
      COALESCE(SUM(cost_micro),0) AS total_cost, COALESCE(SUM(payout_micro-2*cost_micro),0) AS fair_net_x2
      FROM study_quotes_v13""")[0]
    return {k:int(row[k]) for k in ("quotes","matched","wins","total_cost","fair_net_x2")}

def study(db,api,clock=time.time):
    now=int(clock()); batch=now//STEP*STEP
    db.query(SCHEMA)
    settle(db,now)
    initial=totals(db)
    errors=0
    diagnostics={}
    def note(exc):
        nonlocal errors
        errors+=1
        key=("API:"+str(exc)) if isinstance(exc,PublicError) else type(exc).__name__
        diagnostics[key]=diagnostics.get(key,0)+1
    discovered=[]
    current=set((r["symbol"],r["kind"]) for r in db.query("SELECT symbol,kind FROM study_quotes_v13 WHERE batch=?",(batch,)))
    new=0
    for symbol,family in catalogue(api.symbols()):
        try:
            available=types_available(api.contracts(symbol))
            discovered.append(dict(symbol=symbol,family=family,state="VERIFICADO",digital_types=len(available&DIGITAL),all_types=len(available)))
        except Exception as e:
            note(e)
            discovered.append(dict(symbol=symbol,family=family,state="FALHA",digital_types=0,all_types=0))
            continue
        if symbol not in SYMBOLS: continue
        for kind in PARITY:
            if kind not in available or (symbol,kind) in current or initial["quotes"]+new>=CAP_QUOTES:
                continue
            try:
                p=api.quote(symbol,kind)
                q=observation(symbol,kind,batch,int(clock()),p)
                insert(db,q)
                new+=1
            except Exception as e:
                note(e)
    count=totals(db)
    reference=(round(10000*count["fair_net_x2"]/(2*count["total_cost"])) if count["total_cost"] else None)
    return dict(version="1.3",source="API PUBLICA - SOMENTE PESQUISA",generated=now,
                state="PARCIAL" if errors or not discovered else "VERIFICADO",
                markets=discovered,quotes=count["quotes"],matched=count["matched"],
                new_quotes=new,failures=errors,storage_limit=CAP_QUOTES,neutral_reference_bp=reference,diagnostics=diagnostics)

def blocked(exc=None):
    return dict(version="1.3",source="API PUBLICA - SOMENTE PESQUISA",generated=int(time.time()),
                state="BLOQUEADO",markets=[],quotes=None,matched=None,new_quotes=None,failures=1,storage_limit=CAP_QUOTES,neutral_reference_bp=None,
                diagnostics={type(exc).__name__ if exc else "Unavailable":1})

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,default=Path("study_status.json"))
    a=ap.parse_args()
    try:
        result=study(D1(),PublicAPI())
    except Exception as exc:
        result=blocked(exc)
    a.out.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
    path=os.getenv("GITHUB_STEP_SUMMARY")
    if path:
        with open(path,"a",encoding="utf-8") as f:
            f.write("\n## V1.3 — pesquisa pública de contratos, sem ordens\n\n")
            f.write(f"Estado: {result['state']}; cotações acumuladas: {result['quotes']}; amostras prospectivas pareadas: {result['matched']}; falhas: {result['failures']}.\n")
            f.write("Uma amostra pareada não é um contrato executado; nenhum lucro estimado ou sinal publicado.\n")
            f.write("\n| Família | Símbolo | Tipos digitais catalogados | Estado |\n|---|---|---:|---|\n")
            for m in result["markets"]:
                f.write(f"| {m['family']} | {m['symbol']} | {m['digital_types']} | {m['state']} |\n")
if __name__=="__main__":
    main()
