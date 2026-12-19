import unittest
from collector import *
class Tests(unittest.TestCase):
 def setUp(self): self.db=Local(':memory:'); self.db.query(SCHEMA); self.addCleanup(self.db.db.close)
 def test_normalize(self): self.assertEqual(normalize({'pip_size':3,'history':{'times':[10],'prices':[Decimal('12.1')]}},10),[[10,'12.100']])
 def test_missing_precision(self):
  with self.assertRaises(ValueError): normalize({'history':{'times':[1],'prices':[1]}},1)
 def test_conflicting(self):
  with self.assertRaises(ValueError): normalize({'pip_size':1,'history':{'times':[1,1],'prices':[1,2]}},1)
 def test_roundtrip(self):
  rows=fixture('A',1800); self.assertEqual(unpack(*pack(rows)),rows)
 def test_idempotent(self):
  rows=fixture('A',1800); save(self.db,'A',1800,rows); save(self.db,'A',1800,rows); self.assertEqual(self.db.query('SELECT count(*) AS n FROM blocks')[0]['n'],1)
 def test_recover(self):
  rows=fixture('A',1800); save(self.db,'A',1800,rows[:30]); self.assertIn(1800,pending(self.db,'A',3600,1,1)); save(self.db,'A',1800,rows); self.assertEqual(pending(self.db,'A',3600,1,1),[])
 def test_revision(self):
  save(self.db,'A',1800,[[1800,'1.0']]);
  with self.assertRaises(ValueError): save(self.db,'A',1800,[[1800,'2.0']])
 def test_coverage(self):
  r,e=run(self.db,fixture,86400,48,4); self.assertEqual(sum(x['ticks'] for x in r),36000); self.assertEqual(r[0]['coverage_24h'],8.33); self.assertFalse(e)
 def test_guard(self):
  from unittest.mock import patch
  with patch.dict(os.environ,{'FREE_PLAN_CONFIRMED':'no'}):
   with self.assertRaises(RuntimeError):D1()
 def test_gap(self):
  r,e=run(self.db,lambda *_:[],86400,1,1); self.assertEqual(len(e),5); self.assertEqual(r[0]['coverage_24h'],0)
if __name__=='__main__': unittest.main()
