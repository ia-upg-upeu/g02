import unittest, tempfile, zipfile, hashlib, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from pilot_logic import batch_size_at,validate_prefix
from audit_sources import audit
class TestCP1(unittest.TestCase):
    def test_full_batch(self): self.assertEqual(batch_size_at(0,20),8)
    def test_last_batch(self): self.assertEqual(batch_size_at(19,20),4)
    def test_small_batch(self): self.assertEqual(batch_size_at(2,3),3)
    def test_invalid_batch(self):
        with self.assertRaises(ValueError): batch_size_at(3,3)
    def test_prefix(self): self.assertEqual(validate_prefix([1,2],[1,2,3]),2)
    def test_prefix_mismatch(self):
        with self.assertRaises(ValueError):validate_prefix([1,2],[1,3,4])
    def test_no_answer(self):
        with self.assertRaises(ValueError):validate_prefix([1],[1])
    def test_length(self):
        with self.assertRaises(ValueError):validate_prefix([1],[1]*257)
    def test_audit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);f=p/'dummy.zip'
            with zipfile.ZipFile(f,'w') as z:z.writestr('example.txt','artificial')
            h=hashlib.sha256(f.read_bytes()).hexdigest();r=audit(p,[{'file':f.name,'sha256':h}])[0];self.assertTrue(r['match'] and r['crc_ok'])
            self.assertFalse(audit(p,[{'file':f.name,'sha256':'bad'}])[0]['match'])
            self.assertFalse(audit(p,[{'file':'absent.zip','sha256':h}])[0]['crc_ok'])
    def test_duplicate_manifest(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):audit(Path(t),[{'file':'a.zip','sha256':'bad'},{'file':'A.ZIP','sha256':'bad'}])
    def test_manifest_traversal(self):
        with tempfile.TemporaryDirectory() as t:
            for name in ('../a.zip','..'+chr(92)+'a.zip','C:a.zip','..'):
                with self.subTest(name=name),self.assertRaises(ValueError):audit(Path(t),[{'file':name,'sha256':'bad'}])
if __name__=='__main__':unittest.main()
