import unittest, tempfile, json, sys, types, os
from unittest.mock import patch
from collector import Local,SCHEMA,save,normalize,fixture,get_history,D1,STEP,SYMBOLS
from research import conclusion,holm,analyze
from learning import MODELS,Models
from pipeline import run,summary,render,populate_demo
from registry import registry
from preflight import report

class AdditionalTests(unittest.TestCase):
 def setUp(self):
  self.db=Local(':memory:');self.db.query(SCHEMA);self.addCleanup(self.db.db.close)
 def test_01_reversal(self):
  self.assertEqual(conclusion([{'p_adjusted':.001,'effect':x} for x in (1,-1,1)],13),'SEM EVIDENCIA REPLICADA')
 def test_02_consistent(self):
  self.assertTrue(conclusion([{'p_adjusted':.001,'effect':1}]*3,13).startswith('ANOMALIA'))
 def test_03_missing(self):
  self.assertEqual(conclusion([{'p_adjusted':None,'effect':1}]*3,13),'INCONCLUSIVO')
 def test_04_nonsignificant(self):
  self.assertEqual(conclusion([{'p_adjusted':.2,'effect':1}]*3,13),'SEM EVIDENCIA REPLICADA')
 def test_05_holm_reset(self):
  a=[{'p':None,'p_adjusted':.01}];holm(a);self.assertIsNone(a[0]['p_adjusted'])
 def test_06_catalog(self):self.assertEqual(len(registry()),200)
 def test_07_models(self):self.assertEqual(len(MODELS),10)
 def test_08_probabilities(self):
  m=Models([(2,(1,2),3)]*10)
  for k in MODELS:self.assertAlmostEqual(sum(m.distribution(k,(1,2))),1)
 def test_09_precision_fraction(self):
  with self.assertRaises(ValueError):normalize({'pip_size':1.5,'history':{'times':[1],'prices':[1]}},0)
 def test_10_timestamp_fraction(self):
  with self.assertRaises(ValueError):normalize({'pip_size':1,'history':{'times':[1.5],'prices':[1]}},0)
 def test_11_order(self):
  with self.assertRaises(ValueError):save(self.db,'X',0,[[2,'1.0'],[1,'1.0']])
 def test_12_duplicate(self):
  with self.assertRaises(ValueError):save(self.db,'X',0,[[2,'1.0'],[2,'1.0']])
 def test_13_outside(self):
  with self.assertRaises(ValueError):save(self.db,'X',0,[[1800,'1.0']])
 def test_14_price(self):
  with self.assertRaises(ValueError):save(self.db,'X',0,[[2,'nan']])
 def test_15_start(self):
  with self.assertRaises(ValueError):save(self.db,'X',1,[[2,'1.0']])
 def test_16_ws_success(self):
  self.ws_case({'req_id':1,'msg_type':'history','pip_size':3,'history':{'times':[0],'prices':[1.2]}},True)
 def test_17_ws_error(self):self.ws_case({'error':{'code':'test'}},False)
 def test_18_ws_mismatch(self):self.ws_case({'req_id':2,'msg_type':'history'},False)
 def test_19_ws_echo(self):self.ws_case({'echo_req':{'req_id':1},'msg_type':'history','pip_size':3,'history':{'times':[0],'prices':[1.2]}},True)
 def ws_case(self,response,ok):
  class Fake:
   closed=False
   def send(self,s):self.request=json.loads(s)
   def recv(self):return json.dumps(response)
   def close(self):self.closed=True
  fake=Fake()
  with patch.dict(sys.modules,{'websocket':types.SimpleNamespace(create_connection=lambda *_a,**_k:fake)}):
   if ok:self.assertEqual(get_history('X',0),[[0,'1.200']])
   else:
    with self.assertRaises(RuntimeError):get_history('X',0)
  self.assertTrue(fake.closed);self.assertEqual(fake.request['ticks_history'],'X');self.assertNotIn('authorize',fake.request);self.assertEqual(fake.request['end'],str(STEP-1));self.assertNotIn('adjust_start_time',fake.request)
 def test_20_empty_report(self):
  r=run(self.db,86400,1,'FICTICIO');z=summary(r);self.assertEqual(z['available_tests'],0);self.assertEqual(z['states']['INCONCLUSIVO'],200);self.assertEqual(z['ticks'],0)
 def test_21_invalid_window(self):
  with self.assertRaises(ValueError):run(self.db,1,1,'FICTICIO')
 def test_22_invalid_days(self):
  with self.assertRaises(ValueError):run(self.db,86400,0,'FICTICIO')
 def test_23_source(self):
  r=run(self.db,86400,1,'<script>');self.assertIn('&lt;script&gt;',render(r));self.assertEqual(r['risk_source'],'FICTICIO IID')
 def test_24_gap(self):
  save(self.db,SYMBOLS[0],0,fixture(SYMBOLS[0],0)[:50]);r=run(self.db,86400,1,'FICTICIO');self.assertEqual(r['quality'][SYMBOLS[0]]['missing'],86350)
 def test_25_partial_report(self):
  r=run(self.db,86400,1,'FICTICIO');self.assertTrue(all(v['state'].startswith('INCONCLUSIVO') for v in r['models']['markets'].values()))
 def test_26_cloud_disabled(self):
  with patch.dict(os.environ,{'FREE_PLAN_CONFIRMED':'no'}):
   with self.assertRaises(RuntimeError):D1()
 def test_27_preflight_blocked(self):
  with patch('preflight.socket.getaddrinfo',side_effect=OSError),patch('preflight.importlib.util.find_spec',return_value=None):
   r=report();self.assertFalse(r['network_dns']);self.assertEqual(r['api'],{})
 def test_29_preflight_complete(self):
  with patch('preflight.socket.getaddrinfo'),patch('preflight.importlib.util.find_spec',return_value=True),patch('preflight.get_history',return_value=[[1,'1.0']]):
   self.assertTrue(report()['api_complete'])
 def test_30_preflight_api_error(self):
  with patch('preflight.socket.getaddrinfo'),patch('preflight.importlib.util.find_spec',return_value=True),patch('preflight.get_history',side_effect=RuntimeError('Deriv API error: InvalidParameters')):
   r=report();self.assertFalse(r['api_complete']);self.assertEqual(r['api'][SYMBOLS[0]]['api_error'],'Deriv API error: InvalidParameters')
 def test_28_integrity(self):
  save(self.db,SYMBOLS[0],0,fixture(SYMBOLS[0],0));self.db.query("UPDATE blocks SET sha='bad'")
  with self.assertRaises(ValueError):run(self.db,86400,1,'FICTICIO')
