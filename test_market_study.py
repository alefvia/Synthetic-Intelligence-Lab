"""Offline, deterministic research-only tests; no sockets or real prices."""
import json
import unittest
from market_study import *
from collector import SCHEMA as BLOCK_SCHEMA, save

class FakeWS:
    def __init__(self,response): self.response=response; self.sent=None; self.closed=False
    def send(self,s): self.sent=json.loads(s)
    def recv(self): return json.dumps(self.response)
    def close(self): self.closed=True

class FakeAPI:
    def symbols(self):
        return [{"underlying_symbol":s,"underlying_symbol_name":"Volatility (1s)"} for s in SYMBOLS]+[
            {"underlying_symbol":"SKEWTEST","underlying_symbol_name":"Skew Step 4 Up"},
            {"underlying_symbol":"RANGETEST","underlying_symbol_name":"Range Break 100"}]
    def contracts(self,s):
        return {"available":[{"contract_type":k} for k in (PARITY if s in SYMBOLS else ("MULTUP","MULTDOWN"))]}
    def quote(self,s,k): return {"ask_price":"1","payout":"1.90","spot":"100.4","spot_time":1800}

class StudyTests(unittest.TestCase):
    def setUp(self):
        self.db=Local(":memory:")
        self.addCleanup(self.db.db.close)
        self.db.query(BLOCK_SCHEMA)
    def make_q(self,kind="DIGITEVEN"):
        return observation(SYMBOLS[0],kind,1800,1800,FakeAPI().quote(SYMBOLS[0],kind))
    def test_discovery(self):
        c=catalogue(FakeAPI().symbols())
        self.assertEqual(len(c),7)
        self.assertIn(("SKEWTEST","Skew Step"),c)
        self.assertIn(("RANGETEST","Range Break"),c)
    def test_legacy_symbol_fields(self):
        self.assertEqual(catalogue([{"symbol":"OLD","display_name":"Drift Switching 10"}]),[("OLD","Drift Switching")])
    def test_no_auth_or_orders(self):
        ws=FakeWS({"msg_type":"proposal","req_id":1,"proposal":{"ask_price":"1"}})
        api=PublicAPI(lambda *a,**k:ws)
        api.quote(SYMBOLS[0],PARITY[0])
        self.assertTrue(ws.closed)
        self.assertEqual(set(ws.sent),{"proposal","amount","basis","currency","contract_type","duration","duration_unit","underlying_symbol","req_id"})
        with self.assertRaises(ValueError): api._rpc({"buy":"x"},"buy")
        with self.assertRaises(ValueError): api.quote("NOT_ALLOWED",PARITY[0])
    def test_wrong_response(self):
        api=PublicAPI(lambda *a,**k:FakeWS({"msg_type":"history","req_id":1,"history":{}}))
        with self.assertRaises(ValueError): api.symbols()
    def test_quote_stale(self):
        with self.assertRaises(ValueError): observation(SYMBOLS[0],PARITY[0],1800,1900,FakeAPI().quote("", ""))
    def test_quote_invalid_amount(self):
        p=FakeAPI().quote("","");p["ask_price"]="nan"
        with self.assertRaises(ValueError): observation(SYMBOLS[0],PARITY[0],1800,1800,p)
    def test_quote_payoff_invalid(self):
        p=FakeAPI().quote("","");p["payout"]="0.99"
        with self.assertRaises(ValueError): observation(SYMBOLS[0],PARITY[0],1800,1800,p)
    def test_match_proxy(self):
        q=self.make_q()
        self.assertEqual(q["target"],1802)
        rows=[[1800,"100.4"],[1801,"100.5"],[1802,"100.6"]]
        self.assertEqual(resolve(q,rows),1)
        self.assertEqual(resolve(self.make_q(PARITY[1]),rows),0)
    def test_no_fill_missing_tick(self):
        self.assertIsNone(resolve(self.make_q(),[[1800,"100.4"],[1802,"100.6"]]))
    def test_no_match_wrong_anchor(self):
        self.assertIsNone(resolve(self.make_q(),[[1800,"100.5"],[1801,"100.5"],[1802,"100.6"]]))
    def test_idempotent_and_reference(self):
        r=study(self.db,FakeAPI(),lambda:1800)
        self.assertEqual(r["quotes"],10)
        self.assertEqual(r["neutral_reference_bp"],-500)
        self.assertEqual(r["matched"],0)
        self.assertEqual(r["state"],"VERIFICADO")
        self.assertEqual(study(self.db,FakeAPI(),lambda:1800)["new_quotes"],0)
        save(self.db,SYMBOLS[0],1800,[[1800,"100.4"],[1801,"100.5"],[1802,"100.6"]])
        self.assertEqual(settle(self.db,2000),2)
        self.assertEqual(totals(self.db)["matched"],2)
        self.assertEqual(totals(self.db)["wins"],1)
        self.assertEqual(settle(self.db,2000),0)
    def test_partial(self):
        class Fail(FakeAPI):
            def quote(self,*a): raise PublicError("FixtureError")
        r=study(self.db,Fail(),lambda:1800)
        self.assertEqual(r["state"],"PARCIAL")
        self.assertEqual(r["quotes"],0)
        self.assertEqual(r["diagnostics"],{"API:FixtureError":10})
    def test_blocked_does_not_fake_zeros(self):
        self.assertIsNone(blocked()["quotes"])
        self.assertIsNone(blocked()["neutral_reference_bp"])
