import unittest
from diagnostics import inspect,demo
class DiagnosticsTests(unittest.TestCase):
    def test_complete(self): self.assertEqual(inspect([(0,1),(1,2)],0,2)['coverage'],1)
    def test_empty(self): self.assertEqual(inspect([],0,10)['missing'],10)
    def test_edges(self): self.assertEqual(inspect([(2,1)],0,5)['gaps'],2)
    def test_middle(self): self.assertEqual(inspect([(0,1),(3,2)],0,4)['longest_gap'],2)
    def test_duplicate(self):
        with self.assertRaises(ValueError): inspect([(0,1),(0,2)],0,2)
    def test_digit(self):
        with self.assertRaises(ValueError): inspect([(0,10)],0,2)
    def test_window(self):
        with self.assertRaises(ValueError): inspect([],1,1)
    def test_entropy(self): self.assertEqual(inspect([(0,1),(1,2)],0,2)['entropy_bits'],1)
    def test_constant(self): self.assertEqual(inspect([(0,1),(1,1)],0,2)['entropy_bits'],0)
    def test_demo(self): self.assertEqual(demo()['interrupted']['missing'],1000)
