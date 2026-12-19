import unittest, json, copy
from collector import Local,SCHEMA,SYMBOLS,save
import decision as d
import decision_view as view
import market_study as ms
import pipeline
END=1797717600
class DecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db=Local(":memory:")
        db.query(SCHEMA)
        cls.report=pipeline.run(db,END,1,d.SOURCE)
        db.db.close()
    def setUp(self):
        self.db=Local(":memory:")
        self.addCleanup(self.db.db.close)
        self.db.query(SCHEMA)
        self.db.query(ms.SCHEMA)
    def fake(self):
        return d.audit_snapshot(self.report,'123')
    def snap(self):
        return d.decision(self.db,END,END+100)
    def add(self,kind,outcome,t=END-1800):
        ms.insert(self.db,dict(batch=t,symbol=SYMBOLS[0],kind=kind,observed=t,spot_epoch=t,spot='1.2',target=t+2,cost_micro=1000000,payout_micro=1930000))
        self.db.query("UPDATE study_quotes_v13 SET outcome=? WHERE kind=? AND batch=?",(outcome,kind,t))
    def test_no_data(self):
        m=view.sanitize(self.snap())['markets'][0]
        self.assertIsNone(m['audit'])
        self.assertIsNone(m['quotes']['neutral_bp'])
        self.assertEqual(m['state'],'DADOS_INSUFICIENTES')
    def test_coverage(self):
        save(self.db,SYMBOLS[0],END-1800,[[END-1,'1.0']])
        p=d.phases(self.db,END)[SYMBOLS[0]]
        self.assertEqual([r['ticks'] for r in p],[0,0,1])
        self.assertEqual([r['expected'] for r in p],[50400,18000,18000])
    def test_minimum_gate(self):
        p=[dict(ticks=17100,expected=18000) for _ in range(3)]
        self.assertTrue(d.quality_gate(p))
        p[1]['ticks']-=1
        self.assertFalse(d.quality_gate(p))
    def test_reject_demo(self):
        with self.assertRaises(ValueError): d.audit_snapshot(dict(self.report,source='FICTICIO'),1)
    def test_bad_window(self):
        with self.assertRaises(ValueError): d.bounds(END-1)
    def test_record(self):
        a=self.fake()
        d.save_audit(self.db,a)
        self.assertEqual(d.load_audit(self.db),a)
        self.assertEqual(view.sanitize(self.snap())['markets'][0]['audit']['inconclusive'],40)
    def test_old_record(self):
        a=self.fake();d.save_audit(self.db,a)
        d.save_audit(self.db,dict(a,end=END-1800))
        self.assertEqual(d.load_audit(self.db)['end'],END)
    def test_parity_and_prices(self):
        self.add('DIGITEVEN',1);self.add('DIGITODD',0)
        m=view.sanitize(self.snap())['markets'][0]
        self.assertEqual(m['quotes'],dict(quotes=2,matched=2,targets=1,neutral_bp=-350,break_even_bp=5181))
        self.assertEqual([x['net'] for x in m['history']],[930000,-1000000])
    def test_null_exclusion(self):
        self.add('DIGITEVEN',None)
        m=view.sanitize(self.snap())['markets'][0]
        self.assertEqual(m['history'],[])
        self.assertEqual(m['quotes']['matched'],0)
    def test_invalid_history(self):
        self.add('DIGITEVEN',0)
        v=self.snap();v['markets'][0]['history'][0]['net']=9999
        with self.assertRaises(ValueError): view.sanitize(v)
    def test_reject_fake_state(self):
        v=self.snap();v['markets'][0]['state']='INVESTIGAR_EVIDENCIA'
        with self.assertRaises(ValueError): view.sanitize(v)
    def test_never_publish_secret(self):
        v=self.snap();v['markets'][0]['secret']='PRIVATE'
        self.assertNotIn('PRIVATE',view.render(view.START+view.END,view.sanitize(v)))
    def test_reject_invalid_name(self):
        a=self.fake();a['markets'][0]['ranked'][1]['test']='<script>'
        d.save_audit(self.db,a)
        with self.assertRaises(ValueError): view.sanitize(self.snap())
    def test_expired(self):
        p=[dict(ticks=18000,expected=18000)]*3
        self.assertEqual(d.state(p,{},d.MAX_STALE+1,{}),'AUDITORIA_PENDENTE')
    def test_replicated(self):
        p=[dict(ticks=18000,expected=18000)]*3
        a=dict(periods=p,anomalies=1,model=d.MODELS[1],inconclusive=0)
        self.assertEqual(d.state(p,a,0,{}),'INVESTIGAR_EVIDENCIA')
        a['anomalies']=0
        self.assertEqual(d.state(p,a,0,{}),'SEM_VANTAGEM_DEMONSTRADA')
    def test_blocked(self):
        self.assertNotIn('payload',view.sanitize(dict(version="1.4",source=d.STUDY_SOURCE,state='BLOQUEADO',payload='PRIVATE')))
