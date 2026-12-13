import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Deployment(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = self.root/'Notas livres'
        self.base.mkdir()
        self.note = self.base/'Trabalho.md'
        self.note.write_text('---\nstatus: open\n---\n# Plano\nnext: Verificar estoque\nPrivado: nunca exportar')
        self.home = self.root/'runtime'

    def cli(self, *args, answers='', fail=False):
        env = dict(os.environ, INITIATIVE_HOME=str(self.home))
        result = subprocess.run([sys.executable, 'kit.py', *args], cwd=ROOT, env=env,
                                text=True, input=answers, capture_output=True, timeout=10)
        self.assertEqual(result.returncode != 0, fail, result.stdout + result.stderr)
        return result.stdout

    def setup_answers(self, action='checklist', provider='local'):
        return '\n'.join(['existente',str(self.base),'sim','Trabalho.md','sim','status','open','next',
                          'estoque','Conferir materiais','não','nenhuma',provider,action,'15','SIM',''])

    def test_cancel_no_write(self):
        self.cli('setup',answers='existente\n'+str(self.base)+'\nnão\n')
        self.assertFalse(self.home.exists())

    def test_existing_and_pause(self):
        before = self.note.read_bytes()
        output = self.cli('setup',answers=self.setup_answers())
        self.assertNotIn('nunca exportar',output)
        self.cli('tick')
        self.cli('tick')
        self.assertEqual(self.note.read_bytes(),before)
        files = list((self.home/'outbox').glob('*.md'))
        self.assertEqual(len(files),1)
        self.assertIn('Verificar estoque',files[0].read_text())
        self.assertNotIn('nunca exportar',files[0].read_text())
        self.note.write_text('status: paused\nnext: outro')
        self.assertIn('bloqueado',self.cli('tick'))
        self.assertEqual(json.loads(self.cli('current')),[])

    def test_demo_cards_and_revocation(self):
        self.cli('setup',answers=self.setup_answers('rascunho','demo'))
        self.cli('tick')
        self.assertEqual(len(json.loads(self.cli('current'))),1)
        self.cli('pause')
        self.assertIn('pausado',self.cli('tick'))
        self.assertEqual(json.loads(self.cli('current')),[])

    def test_starter(self):
        self.cli('setup',answers='nova\noficina\nPreparar materiais\nnenhuma\nlocal\nnenhuma\n30\nSIM\n')
        self.assertTrue((self.home/'Projetos/oficina/Mapa.md').is_file())
        self.cli('tick')
        self.assertFalse((self.home/'outbox').exists())
        self.cli('timer')
        self.assertTrue(list((self.home/'units').glob('*.timer')))

    def test_link_refused(self):
        self.note.unlink()
        self.note.symlink_to(self.root/'out')
        (self.root/'out').write_text('não mostrar')
        self.cli('setup',answers=self.setup_answers(),fail=True)
        self.assertFalse(self.home.exists())

    def test_ambiguous(self):
        self.cli('setup',answers=self.setup_answers())
        self.note.write_text('status: open\nstatus: closed\nnext: ação')
        self.assertIn('bloqueado',self.cli('tick'))

    def test_icm_dated_status(self):
        self.note.write_text('Situação: Ativo · vigente · 12/12/2026\nnext: preparar')
        answers = self.setup_answers().replace('status\nopen','situação\nAtivo')
        self.cli('setup',answers=answers)
        self.assertIn('estoque',self.cli('plan'))
        self.note.write_text('Situação: Ativo · provisório\nnext: preparar')
        self.assertIn('bloqueado',self.cli('tick'))

    def test_read_only_source_rotation(self):
        self.cli('setup',answers=self.setup_answers())
        self.cli('tick')
        source = self.root/'other.md'
        self.note.rename(source)
        self.note.symlink_to(source)
        self.cli('tick',fail=True)

    def test_no_output_override(self):
        self.cli('setup',answers=self.setup_answers())
        self.cli('tick')
        output = next((self.home/'outbox').glob('*.md'))
        output.write_text('Intervenção humana')
        self.cli('tick',fail=True)
        self.assertEqual(output.read_text(),'Intervenção humana')

    def test_metadata_only(self):
        self.cli('setup',answers=self.setup_answers().replace('open\nnext','open\n'))
        self.cli('tick')
        self.assertNotIn('Verificar estoque',next((self.home/'outbox').glob('*.md')).read_text())

    def test_denied_model(self):
        self.cli('setup',answers=self.setup_answers().replace('local\n','hermes\nprovedor\nmodelo\nnão\n'))
        self.assertFalse(self.home.exists())

    def test_read_only_inventory(self):
        jobs = self.root/'jobs.json'
        jobs.write_text(json.dumps({'jobs':[{'name':'Resumo','enabled':True,'schedule':{'expr':'0 7 * * *'},'prompt':'não mostrar'}]}))
        output = self.cli('agenda','hermes',str(jobs))
        self.assertIn('Resumo',output)
        self.assertNotIn('não mostrar',output)
        self.assertFalse(self.home.exists())
