import unittest
from ranking import rank
class RankingTests(unittest.TestCase):
 def test_missing_last(self):
  r={'markets':[{'symbol':'X','periods':[{'tests':[{'test':'a','p_adjusted':None,'effect':None},{'test':'b','p_adjusted':.2,'effect':.1}]}]*3}],'conclusions':[{'symbol':'X','test':t,'state':'INCONCLUSIVO'} for t in 'ab']}
  self.assertEqual([x['test'] for x in rank(r)],['b','a'])
 def test_empty(self):self.assertEqual(rank({'markets':[]}),[])
