import tempfile
import unittest
from pathlib import Path
from tools.multiplatform_engine.devsphere_engine import scaffold, verify, environment

class MultiPlatformTests(unittest.TestCase):
    def test_python_scaffold(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'app'; r=scaffold('python-cli',p)
            self.assertIn('app/__main__.py',r['created_files'])
            self.assertTrue((p/'tests/test_app.py').exists())
    def test_refuses_nonempty_destination(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'existing'; p.mkdir(); (p/'keep').write_text('safe')
            with self.assertRaises(FileExistsError): scaffold('python-cli',p)
            self.assertEqual((p/'keep').read_text(),'safe')
    def test_all_templates_create_files(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ('ios-swiftui','cpp-cmake','rust-cli','go-cli','shell'):
                self.assertTrue(scaffold(name,Path(d)/name)['created_files'])
    def test_unknown_project_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(verify(d,True,True)['overall'],'BLOCKED')
    def test_environment_schema(self):
        e=environment(); self.assertIn('ios_build_capable',e); self.assertIn('tools',e)

if __name__=='__main__': unittest.main()