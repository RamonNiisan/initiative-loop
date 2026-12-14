import datetime as dt
import unittest
from initiative_gate import choose, reserve, budget, feedback

class Gate(unittest.TestCase):
    def setUp(self):
        self.n=dt.datetime.fromisoformat('2026-12-14T14:00:00-03:00')
        self.p=dict(enabled=True,outreach=True,limit_per_day=6)
        self.a=dict(id='work',destino='conversa',tipo='ideia',proposta='Uma hipótese concreta para comparar duas escolhas diferentes?',at=self.n.timestamp()-120,rev='abc')
        self.s={'cards':[self.a]}
    def pick(self):return choose(self.p,self.s,self.n,'abc',0)
    def test_optin(self):
        self.assertEqual(self.pick(),self.a); self.p.pop('outreach');self.assertIsNone(self.pick())
    def test_stale(self):
        self.a['rev']='old'; self.assertIsNone(self.pick())
        self.a['rev']='abc';self.a['at']=self.n.timestamp()-86401;self.assertIsNone(self.pick())
    def test_quiet(self):
        self.n=self.n.replace(hour=22);self.assertIsNone(self.pick())
    def test_reserved(self):
        reserve(self.s,self.a,self.n);self.assertIsNone(self.pick());self.n+=dt.timedelta(hours=5);self.assertIsNone(self.pick())
    def test_pause(self):
        reserve(self.s,self.a,self.n);feedback(self.s,'pause as iniciativas',self.n);self.assertTrue(self.s['muted']);self.assertIsNone(self.pick())
    def test_feedback(self):
        reserve(self.s,self.a,self.n);feedback(self.s,'isso foi útil',self.n);self.assertEqual(self.s['feedback'][0]['voto'],'útil')
    def test_keep_private(self):
        self.a['destino']='guardar';self.assertIsNone(self.pick())
    def test_budget(self):
        self.assertLess(budget(self.p,self.n.replace(hour=1)),budget(self.p,self.n))
