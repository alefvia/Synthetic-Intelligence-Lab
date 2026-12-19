import unittest, random, math
from collector import Local, SCHEMA, STEP, fixture, save, pack
from research import audit, analyze, chi_tail, holm, make_html, read_rows
class ResearchTests(unittest.TestCase):
 def test_chi_tail(self):
  self.assertAlmostEqual(chi_tail(3.8414588,1),.05,places=6)
  self.assertAlmostEqual(chi_tail(5.9914645,2),.05,places=6)
  self.assertAlmostEqual(chi_tail(16.9189776,9),.05,places=6)
 def test_holm(self):
  x=[{'p':.01},{'p':.03},{'p':None}];holm(x)
  self.assertEqual([a['p_adjusted'] for a in x],[.03,.06,None])
 def test_gap_blocks_pair(self):
  a=analyze([(0,1),(2,2)],0,3);self.assertEqual(a['nonoverlapping_pairs'],0);self.assertEqual(a['gaps'],1)
 def test_insufficient(self):
  self.assertTrue(all(t['p'] is None for t in analyze([(0,1)],0,10000)['tests']))
 def test_biased_data(self):
  rng=random.Random(4);a=analyze(((i,0 if rng.random()<.5 else rng.randrange(10)) for i in range(5000)),0,5000)
  self.assertLess(a['tests'][0]['p'],1e-12)
 def test_pairs_dependence(self):
  rng=random.Random(7);ds=[rng.randrange(10) for _ in range(5000)];a=analyze(((i,d) for i,d in enumerate(x for d in ds for x in (d,d))),0,10000)
  self.assertLess(a['tests'][12]['p'],1e-12)
 def test_bad_order(self):
  with self.assertRaises(ValueError): analyze([(1,1),(1,2)],0,10)
 def test_audit(self):
  db=Local(':memory:');self.addCleanup(db.db.close);db.query(SCHEMA)
  for t in range(0,48*STEP,STEP):save(db,'A',t,fixture('A',t))
  a=audit(db,48*STEP,1,'FICTICIO',('A',));self.assertEqual(a['planned_tests'],120);self.assertEqual(sum(p['n'] for p in a['markets'][0]['periods']),86400);self.assertTrue(all(p['coverage']==1 for p in a['markets'][0]['periods']));self.assertIn('FICTICIO',make_html(a))
 def test_no_data(self):
  db=Local(':memory:');self.addCleanup(db.db.close);db.query(SCHEMA);a=audit(db,48*STEP,1,'FICTICIO',('A',));self.assertTrue(all(c['state']=='INCONCLUSIVO' for c in a['conclusions']))
 def test_corrupt(self):
  db=Local(':memory:');self.addCleanup(db.db.close);db.query(SCHEMA);blob,sha=pack([[0,'1.0']]);db.query('INSERT INTO blocks VALUES(?,?,?,?,?,?)',('A',0,1,1799,blob,'wrong'))
  with self.assertRaises(ValueError):list(read_rows(db,'A',0,STEP))
