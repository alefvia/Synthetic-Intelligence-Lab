import math,random,unittest,tempfile
from pathlib import Path
from learning import examples,Models,MODELS,CONTEXTUAL,evaluate,study,controls,from_db,render
from collector import Local,SCHEMA,save,fixture,STEP

class LearningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.control=controls()
    def test_causal_context(self):
        self.assertEqual(list(examples([(0,2),(1,3),(2,4),(3,5)],0,4)),[(2,(2,3),4),(3,(3,4),5)])
    def test_gap_resets(self):
        self.assertEqual(list(examples([(0,2),(1,3),(3,4),(4,5),(5,6)],0,6)),[(5,(4,5),6)])
    def test_order_rejected(self):
        with self.assertRaises(ValueError):list(examples([(1,1),(1,2)],0,5))
    def test_digit_rejected(self):
        with self.assertRaises(ValueError):list(examples([(0,10)],0,5))
    def test_bounds_rejected(self):
        with self.assertRaises(ValueError):list(examples([(5,0)],0,5))
    def test_probabilities(self):
        model=Models([(2,(1,2),3)]*30)
        for name in MODELS:
            p=model.distribution(name,(1,2));self.assertAlmostEqual(sum(p),1);self.assertTrue(all(x>0 for x in p))
    def test_unseen_context(self):
        model=Models([(2,(1,2),3)]*30);self.assertEqual(model.distribution('contexto_2',(7,8)),model.marginal)
    def test_uniform_scores(self):
        m=Models([]); scores,_=evaluate(m,[(2,(1,2),3)],('uniforme',));self.assertAlmostEqual(scores['uniforme']['log_loss'],math.log(10));self.assertAlmostEqual(scores['uniforme']['brier'],.9)
    def test_inadequate_coverage(self):
        r=study([[],[],[]],[0,1800,3600,5400]);self.assertIn('INCONCLUSIVO',r['state'])
    def test_period_context_not_shared(self):
        rows=[(t,t%10) for t in range(5400)];r=study([rows[:1800],rows[1800:3600],rows[3600:]],[0,1800,3600,5400]);self.assertEqual([q['examples'] for q in r['quality']],[1798]*3)
    def test_uniform_control(self):
        self.assertEqual(self.control['markets']['IID uniforme']['state'],'SEM GANHO CONTEXTUAL REPLICADO')
    def test_marginal_control(self):
        self.assertEqual(self.control['markets']['IID com vies marginal']['state'],'SEM GANHO CONTEXTUAL REPLICADO')
    def test_stable_control(self):
        r=self.control['markets']['Dependencia artificial estavel'];self.assertIn(r['selected_on_validation'],CONTEXTUAL);self.assertGreater(r['final_gain_vs_marginal'],.1);self.assertEqual(r['state'],'GANHO DESCRITIVO - investigar')
    def test_shift_control(self):
        r=self.control['markets']['Dependencia que desaparece'];self.assertIn(r['selected_on_validation'],CONTEXTUAL);self.assertLess(r['final_gain_vs_marginal'],0)
    def test_final_only_selected_and_baselines(self):
        for r in self.control['markets'].values():self.assertEqual(set(r['final']),{'uniforme','marginal',r['selected_on_validation']})
    def test_final_changes_do_not_affect_selection(self):
        rng=random.Random(22);rows=[(t,rng.randrange(10)) for t in range(5400)];parts=[rows[:1800],rows[1800:3600],rows[3600:]];bounds=[0,1800,3600,5400];a=study(parts,bounds);parts[2]=[(t,0) for t in range(3600,5400)];b=study(parts,bounds);self.assertEqual(a['validation'],b['validation']);self.assertEqual(a['selected_on_validation'],b['selected_on_validation'])
    def test_database_integration(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Local(Path(tmp)/'demo.sqlite');db.query(SCHEMA)
            for start in range(0,48*STEP,STEP):save(db,'TEST',start,fixture('TEST',start))
            r=from_db(db,48*STEP,1,('TEST',));self.assertEqual(sum(q['ticks'] for q in r['markets']['TEST']['quality']),86400);db.db.close()
    def test_report_escapes(self):
        self.assertIn('&lt;script&gt;',render({'source':'<script>','markets':{}}))
