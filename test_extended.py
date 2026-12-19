import unittest, random
from research import analyze
class ExtendedTests(unittest.TestCase):
 def test_count(self):
  r=random.Random(5); a=analyze(((i,r.randrange(10)) for i in range(10000)),0,10000); self.assertEqual(len(a['tests']),40); self.assertTrue(all(t['p'] is not None for t in a['tests']))
 def test_constant(self):
  a=analyze(((i,0) for i in range(10000)),0,10000); self.assertTrue(all(t['effect']>0 for t in a['tests'][13:]))
 def test_gap(self):
  a=analyze([(0,0),(2,0)],0,3); self.assertTrue(all(t['p'] is None for t in a['tests']))
 def test_threshold(self):
  a=analyze(((i,i%10) for i in range(10000)),0,10000); self.assertTrue(all(abs(t['effect'])<1e-10 for t in a['tests'][33:]))
