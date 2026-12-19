import unittest
from simulator import simulate
from validation import experiment
class SimulatorTests(unittest.TestCase):
 def test_all_loss(self):
  r=simulate(0,.8,10,3,1,3);self.assertEqual(r['mean_net'],-3);self.assertEqual(r['depleted_fraction'],1)
 def test_all_win(self):
  r=simulate(1,.8,10,3,1,3);self.assertAlmostEqual(r['mean_net'],8);self.assertEqual(r['median_drawdown'],0)
 def test_expectation(self):
  r=simulate(.5,.8,10,100,42,100);self.assertAlmostEqual(r['expectation_per_trial'],-.1);self.assertAlmostEqual(r['break_even'],5/9)
 def test_determinism(self):self.assertEqual(simulate(paths=20),simulate(paths=20))
 def test_bounds(self):
  for kw in ({'p':-1},{'payout':-1},{'paths':10001},{'trials':2000,'paths':10000},{'initial':0}):
   with self.assertRaises(ValueError):simulate(**kw)
 def test_quantiles(self):
  r=simulate(paths=100);self.assertLessEqual(r['q05'],r['median_net']);self.assertLessEqual(r['median_net'],r['q95'])
 def test_drawdown(self):
  r=simulate(0,.8,3,1,1,10);self.assertEqual(r['median_drawdown'],3)
 def test_source(self):self.assertEqual(simulate(paths=1)['source'],'FICTICIO IID')
class ValidationTests(unittest.TestCase):
 def test_artificial_bias(self):
  r=experiment(2,3000);self.assertEqual(r['results']['vies_artificial']['detections_by_test']['Digito 0'],2)
 def test_artificial_dependency(self):
  r=experiment(2,3000);self.assertEqual(r['results']['dependencia_artificial']['detections_by_test']['Independencia de pares'],2)
 def test_uniform_control(self):self.assertEqual(experiment(2,3000)['results']['uniforme']['replications_with_detection'],0)
 def test_bad_config(self):
  with self.assertRaises(ValueError):experiment(0)
