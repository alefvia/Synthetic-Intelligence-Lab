import shutil,os
from playwright.sync_api import sync_playwright
from pathlib import Path
import time, tempfile, json, subprocess,sys
from collector import Local,SCHEMA,SYMBOLS,STEP,report
import decision as d, market_study as ms, pipeline
from test_decision import DecisionTests
from test_study_publish import valid
# Run the UI test in a temporary sandbox with generated fixtures only.
sandbox=tempfile.TemporaryDirectory()
root=Path(__file__).resolve().parent
os.chdir(sandbox.name)
shutil.copytree(root / 'docs', 'docs')
end=int(time.time()-90)//STEP*STEP
db=Local(':memory:');db.query(SCHEMA);db.query(ms.SCHEMA)
pipeline.populate_demo(db,end,1)
r=pipeline.run(db,end,1,d.SOURCE)
d.save_audit(db,d.audit_snapshot(r,123))
for k,o in zip(ms.PARITY,[1,0]):DecisionTests.add(type("Fake",(),{"db":db})(),k,o,end-1800)
def dump(f,v):Path(f).write_text(json.dumps(v))
dump("decision_status.json",d.decision(db,end,int(time.time())))
dump("status.json",dict(source="API PUBLICA - coleta historica",errors=[],end_utc_epoch=end,markets=report(db,end)))
dump("study_status.json",valid())
with tempfile.TemporaryDirectory() as tmp:
 out=Path(tmp)/"site"
 subprocess.run([sys.executable,str(root / "publish_status.py"),"--run-id","123","--out",str(out)],check=True)
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"),args=["--no-sandbox"])
  for width in (360,1280):
   p=b.new_page(viewport=dict(width=width,height=840));errors=[]
   p.on('pageerror',lambda e:errors.append(str(e)))
   p.set_default_timeout(5000)
   p.goto((out/'index.html').as_uri())
   assert p.locator('#research').is_visible(),errors
   assert '51,81%' in p.inner_text('#summary')
   assert '0,93' in p.inner_text('#historyMetrics')
   assert '100,00%' not in p.inner_text('#historyMetrics')
   assert 'Amostra pequena' in p.inner_text('#histRes')
   p.select_option('#kind','DIGITODD')
   assert '-1,00' in p.inner_text('#historyMetrics')
   p.click('#use')
   assert '-3,50%' in p.inner_text('#results')
   p.fill('#hyp-prob','55')
   assert '6,15%' in p.inner_text('#results')
   p.fill('#hyp-prob','101')
   assert 'limite' in p.inner_text('#simRes') or 'Use acertos' in p.inner_text('#simRes')
   p.click('#reset')
   assert '-10,00%' in p.inner_text('#results')
   p.select_option('#market-select','1HZ100V')
   assert '1HZ100V' in p.inner_text('#marketTitle') and p.locator('#use').is_disabled()
   assert p.locator('#rank tbody tr').count()==40
   p.select_option('#filter','INCONCLUSIVO')
   assert not p.locator('#rank tbody tr').count()
   assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
   assert not errors,errors
   p.evaluate("window.scrollTo(0,0)")
   p.screenshot(path=f'local-{width}.png')
   print(width,'OK',flush=True)
  b.close()
