import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from preflight import assess

class TestPreflight(unittest.TestCase):
    def setUp(self):
        self.r={'python':'3.11.9','python_bits':64,'free_disk_gib':25,'ram_available_gib':16,'git_available':False,'vscode_available':True}
    def test_valid(self):
        self.assertTrue(assess(self.r)['python_311_x64']);self.assertTrue(assess(self.r)['ram_available_at_least_12_gib'])
    def test_missing_memory(self):
        del self.r['ram_available_gib'];self.assertIsNone(assess(self.r)['ram_available_at_least_12_gib'])
    def test_insufficient_disk(self):
        self.r['free_disk_gib']=19;self.assertFalse(assess(self.r)['disk_at_least_20_gib'])
    def test_wrong_python(self):
        self.r['python']='3.13.5';self.assertFalse(assess(self.r)['python_311_x64'])
