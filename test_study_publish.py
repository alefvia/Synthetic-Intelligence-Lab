import unittest
from publish_status import sanitize_study,render_study,STUDY_START,STUDY_END
from market_study import blocked

def valid():
    return dict(version="1.3",source="API PUBLICA - SOMENTE PESQUISA",generated=1797710400,
      state="VERIFICADO",markets=[dict(symbol="1HZ10V",family="Volatility 1s",state="VERIFICADO",digital_types=2,all_types=4,secret="PRIVATE")],
      quotes=10,matched=2,new_quotes=10,neutral_reference_bp=-500,failures=0,raw="PRIVATE")

class TestStudyPublish(unittest.TestCase):
    def test_whitelist(self):
        clean=sanitize_study(valid())
        self.assertNotIn("PRIVATE",str(clean))
        page=render_study("A"+STUDY_START+"old"+STUDY_END+"B",clean)
        self.assertIn("-5,00%",page)
        self.assertIn("Amostras prospectivas pareadas",page)
        self.assertNotIn("PRIVATE",page)
    def test_blocked(self):
        self.assertIsNone(sanitize_study(blocked())["quotes"])
    def test_inconsistent(self):
        d=valid(); d["matched"]=100
        with self.assertRaises(ValueError): sanitize_study(d)
    def test_symbol_injection(self):
        d=valid(); d["markets"][0]["symbol"]="<script>"
        with self.assertRaises(ValueError): sanitize_study(d)
    def test_fake_source(self):
        d=valid();d["source"]="FICTICIO"
        with self.assertRaises(ValueError): sanitize_study(d)
