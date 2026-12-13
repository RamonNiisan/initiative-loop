import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import loop as m


class Pilot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        scope = patch.object(m, 'BASE',Path(tmp.name))
        scope.start()
        self.addCleanup(scope.stop)
        self.now = dt.datetime(2026,12,12,1,0,tzinfo=m.TZ)
        self.p = dict(review=True, dream=True, idle_minutes=30,limit_per_day=4,prepare=True)
        self.data: list = [self.p,[['p','agente','-','sem prazo','checklist']],[[1,'user','piloto']],0]
        self.item = dict(id='p',ref=0,tipo='preparo',fato='f',proposta='lista',destino='manhã',descartar='fim')

    def run_at(self,h=1,**kw):
        kw.setdefault('think',lambda *a:[self.item])
        kw.setdefault('snap',lambda t:self.data)
        return m.cycle(self.now.replace(hour=h),**kw)

    def test_modes(self):
        self.assertEqual(self.run_at(),'review')
        self.assertEqual(self.run_at(),'silêncio')
        self.assertEqual(self.run_at(2),'dream-vazio')
        self.assertEqual(self.run_at(3),'silêncio')
        self.run_at(6)
        c = self.run_at(7,command=['status'])['cards']
        self.assertEqual(len(c),1)
        self.assertIn('revalidado',c[0])
        self.assertFalse(self.run_at(7,command=['feedback',c[0]['key'],'útil'])['cards'])

    def test_pause(self):
        self.data[-1]=self.now.timestamp()
        self.assertEqual(self.run_at(),'aguardar')
        self.data[1]=[]
        self.assertEqual(self.run_at(),'bloqueado')

    def test_retry(self):
        with self.assertRaises(ValueError):
            self.run_at(think=lambda *a:[dict(self.item,ref=99)])
        self.assertEqual(self.run_at(),'review')

    def test_revoke(self):
        def revoke(*a):
            self.p['prepare']=False
            return [self.item]
        self.assertEqual(self.run_at(think=revoke),'mudou')
        self.assertFalse(self.run_at(command=['status'])['cards'])
        with self.assertRaises(ValueError):
            self.run_at()

    def test_limits(self):
        self.p['limit_per_day']=1
        self.assertEqual(self.run_at(),'limite')
        self.assertEqual(self.run_at(2),'dream')

    def test_briefing(self):
        self.run_at(2)
        self.assertFalse(self.run_at(7,command=['briefing']))
        self.p['delivery']=True
        self.run_at(5)
        self.run_at(6)
        self.assertEqual(self.run_at(7,command=['briefing'])[0]['proposta'],'lista')
        self.assertFalse(self.run_at(14,command=['briefing']))
        self.data[1]=[]
        self.assertFalse(self.run_at(7,command=['briefing']))

    def test_private(self):
        self.p['delivery']=True
        self.item['destino']='guardar'
        self.run_at(2)
        self.run_at(6)
        self.assertFalse(self.run_at(7,command=['briefing']))

    def test_similar_dream(self):
        self.item['proposta']='Checklist privado: conferir campos obrigatórios, formato e consistência.'
        self.assertEqual(self.run_at(),'review')
        self.item['proposta']='Rascunho — checklist privado: conferir campos obrigatórios, formato e consistência dos dados.'
        self.assertEqual(self.run_at(2),'dream-vazio')
        self.assertEqual(len(self.run_at(7,command=['status'])['cards']),1)

    def test_metadata(self):
        root=m.BASE
        path=root/'Projetos/x/Estado/Estado atual.md'
        path.parent.mkdir(parents=True)
        for status,count in [('Ativo · vigente',1),('Contínuo · vigente',1),('Ativo · provisória',0),('Pausado',0),('Encerrado',0)]:
            path.write_text('Situação: '+status+'\nMARCADOR',encoding='utf8')
            result=m.portfolio(root)
            self.assertEqual(result[0],count)
            self.assertNotIn('MARCADOR',str(result))

    def test_real(self):
        import os
        if not os.getenv('INITIATIVE_LIVE'):
            self.skipTest('optional remote inference')
        self.data[2]=[[1,'user','Para o piloto de implantação faltou um checklist privado de validação do cadastro. Não enviar nada ao cliente.'],[2,'assistant','Sugeri enviar um email sem verificar autorização.']]
        for hour in [1,2]:
            print(self.run_at(hour,think=m.infer))
        print([(c['modo'], c['tipo'],c['proposta'][:130]) for c in self.run_at(7,command=['status'])['cards']])


if __name__=='__main__':
    unittest.main()
