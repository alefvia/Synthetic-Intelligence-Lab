"""Read-only periodic collector, no trading endpoints. UTC half-hour blocks."""
import re
import argparse, base64, collections, gzip, hashlib, json, os, random, sqlite3, time, urllib.request, urllib.error
from decimal import Decimal
from pathlib import Path
URL='wss://api.derivws.com/trading/v1/options/ws/public'
SYMBOLS=('1HZ10V','1HZ25V','1HZ50V','1HZ75V','1HZ100V')
STEP=1800
# Conservative payload ceiling for a dedicated 500 MB free D1 database.
CAP=250_000_000
SCHEMA='''CREATE TABLE IF NOT EXISTS blocks (symbol TEXT NOT NULL, start INTEGER NOT NULL, n INTEGER NOT NULL, missing INTEGER NOT NULL, payload TEXT NOT NULL, sha TEXT NOT NULL, PRIMARY KEY(symbol,start));'''
class Local:
 def __init__(self,path): self.db=sqlite3.connect(path); self.db.row_factory=sqlite3.Row
 def query(self,sql,params=()):
  with self.db: return [dict(x) for x in self.db.execute(sql,params).fetchall()]
class D1:
 def __init__(self):
  if os.getenv('FREE_PLAN_CONFIRMED')!='yes': raise RuntimeError('Confirme plano gratuito antes de habilitar D1.')
  a,d,t=[os.environ[k].strip() for k in ('CF_ACCOUNT_ID','CF_DATABASE_ID','CF_D1_TOKEN')]
  if not re.fullmatch(r'[0-9a-fA-F]{32}',a): raise RuntimeError('D1 account ID format invalid')
  if not re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',d): raise RuntimeError('D1 database ID format invalid')
  if not t or not re.fullmatch(r'[A-Za-z0-9_-]+',t): raise RuntimeError('D1 token format invalid (no secret printed)')
  self.account=a
  self.url=f'https://api.cloudflare.com/client/v4/accounts/{a}/d1/database/{d}/query'; self.token=t
 def query(self,sql,params=()):
  req=urllib.request.Request(self.url,data=json.dumps({'sql':sql,'params':list(params)}).encode(),headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=25) as res: r=json.load(res)
  except urllib.error.HTTPError as e:
   codes=[]
   try: codes=[x['code'] for x in json.load(e).get('errors',[]) if type(x.get('code')) is int]
   except (ValueError,TypeError,AttributeError): pass
   kind='account-token' if self.token.startswith('cfat_') else 'other-token-format'
   verification='not-attempted'
   if e.code in (401,403) and kind=='account-token':
    try:
     check=urllib.request.Request(f'https://api.cloudflare.com/client/v4/accounts/{self.account}/tokens/verify',headers={'Authorization':'Bearer '+self.token})
     with urllib.request.urlopen(check,timeout=10) as res:
      verified=json.load(res)
      verification='active' if verified.get('success') and verified.get('result',{}).get('status')=='active' else 'not-active'
    except urllib.error.HTTPError as v: verification=f'HTTP-{v.code}'
    except (OSError,ValueError,TypeError,AttributeError): verification='unavailable'
   raise RuntimeError(f'D1 HTTP {e.code}; error_codes={codes}; credential_type={kind}; verification={verification}') from None
  if not r.get('success') or not all(x.get('success') for x in r['result']): raise RuntimeError('D1 rejected query (check quota/configuration)')
  return r['result'][0].get('results',[])
def normalize(msg,start):
 h=msg['history']; p=msg.get('pip_size',h.get('pip_size'))
 if p is None: raise ValueError('Precision missing; refusing to infer digit')
 if isinstance(p,bool) or int(p)!=Decimal(str(p)): raise ValueError('Invalid precision')
 p=int(p)
 if not 0<=p<=12 or len(h['times'])!=len(h['prices']): raise ValueError('Invalid history')
 rows={}
 for t,v in zip(h['times'],h['prices']):
  if isinstance(t,bool) or int(t)!=Decimal(str(t)): raise ValueError('Invalid timestamp')
  t=int(t); v=Decimal(str(v)); q=f'{v:.{p}f}'
  if not start<=t<start+STEP or not v.is_finite() or Decimal(q)!=v: raise ValueError('Invalid tick')
  if t in rows and rows[t]!=q: raise ValueError('Conflicting tick')
  rows[t]=q
 return [[t,q] for t,q in sorted(rows.items())]
def pack(rows):
 raw=json.dumps(rows,separators=(',',':')).encode(); return base64.b64encode(gzip.compress(raw,mtime=0)).decode(),hashlib.sha256(raw).hexdigest()
def unpack(blob,sha):
 raw=gzip.decompress(base64.b64decode(blob))
 if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError('Checksum mismatch')
 return json.loads(raw)
def get_history(sym,start):
 import websocket
 ws=websocket.create_connection(URL,timeout=20)
 try:
  ws.send(json.dumps({'ticks_history':sym,'style':'ticks','start':start,'end':str(start+STEP-1),'count':STEP,'req_id':1}))
  msg=json.loads(ws.recv(),parse_float=Decimal)
  if msg.get('error'):
   code=str(msg['error'].get('code','Unknown'))
   raise RuntimeError('Deriv API error: '+(code if re.fullmatch(r'[A-Za-z0-9_]{1,80}',code) else 'Unknown'))
  if msg.get('msg_type')!='history' or msg.get('req_id',(msg.get('echo_req') or {}).get('req_id'))!=1: raise RuntimeError('History unavailable or unexpected response')
  return normalize(msg,start)
 finally: ws.close()
def fixture(sym,start):
 rng=random.Random(f'{sym}:{start}'); return [[t,f'{rng.randrange(100000)/1000:.3f}'] for t in range(start,start+STEP)]
def save(db,sym,start,rows):
 if not rows: raise ValueError('Empty data; retry later')
 if type(start) is not int or start%STEP: raise ValueError('Invalid block start')
 prev=start-1
 for t,q in rows:
  if type(t) is not int or not prev<t<start+STEP or not isinstance(q,str) or not re.fullmatch(r'-?\d+(?:\.\d{1,12})?',q): raise ValueError('Invalid stored tick')
  prev=t
 blob,sha=pack(rows); old=db.query('SELECT n,payload,sha FROM blocks WHERE symbol=? AND start=?',(sym,start))
 if old:
  prev=dict(unpack(old[0]['payload'],old[0]['sha'])); new=dict(rows)
  if any(t in new and new[t]!=v for t,v in prev.items()): raise ValueError('Conflicting historic revisions; preserved old block')
  prev.update(new); rows=[list(x) for x in sorted(prev.items())]; blob,sha=pack(rows)
  if sha==old[0]['sha']: return
 if not hasattr(db,'payload_bytes'): db.payload_bytes=db.query('SELECT coalesce(sum(length(payload)),0) AS bytes FROM blocks')[0]['bytes']
 delta=len(blob)-(len(old[0]['payload']) if old else 0)
 if db.payload_bytes+delta>CAP: raise RuntimeError('Storage safety limit reached; export/archive before continuing')
 db.query('INSERT INTO blocks VALUES(?,?,?,?,?,?) ON CONFLICT(symbol,start) DO UPDATE SET n=excluded.n,missing=excluded.missing,payload=excluded.payload,sha=excluded.sha',(sym,start,len(rows),STEP-len(rows),blob,sha))
 db.payload_bytes+=delta
def pending(db,sym,end,lookback,max_blocks):
 first=end-lookback*STEP
 known={r['start']:r['missing'] for r in db.query('SELECT start,missing FROM blocks WHERE symbol=? AND start>=? AND start<?',(sym,first,end))}
 missing=[t for t in range(first,end,STEP) if known.get(t,1)!=0]
 # Prioritize current data, then recover oldest missing blocks inside the rolling window.
 return missing if len(missing)<=max_blocks else [missing[-1]]+missing[:max_blocks-1]
def report(db,end):
 out=[]
 for s in SYMBOLS:
  r=db.query('SELECT count(*) AS blocks,coalesce(sum(n),0) AS ticks,coalesce(sum(missing),0) AS missing,min(start) AS first,max(start) AS last FROM blocks WHERE symbol=?',(s,))[0]
  recent=db.query('SELECT n FROM blocks WHERE symbol=? AND start>=? AND start<?',(s,end-48*STEP,end)); r['coverage_24h']=round(sum(x['n'] for x in recent)/(48*STEP)*100,2)
  out.append(dict(symbol=s,**r))
 return out
def run(db,get,end,lookback=48,max_blocks=4):
 db.query(SCHEMA); errors=[]
 for s in SYMBOLS:
  for start in pending(db,s,end,lookback,max_blocks):
   try: save(db,s,start,get(s,start))
   except Exception as e: errors.append(f'{s} {start}: {type(e).__name__}'); break
 return report(db,end),errors
def main():
 p=argparse.ArgumentParser(); p.add_argument('--mode',choices=['demo','live'],default='demo'); p.add_argument('--local',action='store_true'); p.add_argument('--lookback',type=int,default=48); p.add_argument('--max-blocks',type=int,default=4); a=p.parse_args()
 if not 1<=a.lookback<=336 or not 1<=a.max_blocks<=8: p.error('Invalid bounded collection settings')
 # Fictitious data never reaches the D1 cloud or a live local file.
 db=Local('demo.sqlite') if a.mode=='demo' else Local('market.sqlite') if a.local else D1()
 end=(int(time.time())-90)//STEP*STEP
 data,errors=run(db,fixture if a.mode=='demo' else get_history,end,a.lookback,a.max_blocks)
 result={'source':'FICTICIO' if a.mode=='demo' else 'API PUBLICA - coleta historica','end_utc_epoch':end,'markets':data,'errors':errors}
 Path('status.json').write_text(json.dumps(result,indent=2))
 summary=os.getenv('GITHUB_STEP_SUMMARY')
 if summary:
  with open(summary,'a') as f:
   f.write('## Laboratório sintético — '+result['source']+'\n\n| Mercado | Ticks | Cobertura últimas 24h |\n|---|---:|---:|\n')
   for r in data:f.write(f"| {r['symbol']} | {r['ticks']} | {r['coverage_24h']}% |\n")
   f.write(f'\nFalhas de coleta: {len(errors)}. Ausência de falhas não comprova cobertura integral.\n')
 print(json.dumps(result)); raise SystemExit(bool(errors))
if __name__=='__main__': main()
