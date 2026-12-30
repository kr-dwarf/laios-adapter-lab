import hashlib,json,tempfile,unittest,zipfile,os
from pathlib import Path
from tools.build import build,build_entries,CODE_FILES,ROOT,revision_value
from tools.verify_package import verify_members,verify_package
class ProductPackage(unittest.TestCase):
    def test_code_allowlist_complete(self):
        self.assertEqual(set(CODE_FILES),{p.name for p in (ROOT/'adapter_lab').glob('*.py')})
    def test_version_bound(self):
        entries,m=build_entries('a'*40);self.assertEqual(m['source_revision'],'a'*40);self.assertIn('__main__.py',entries)
        self.assertEqual(len(m['adapter_fingerprints']),18);self.assertFalse(m['runtime_dependencies'])
    def test_bad_revision(self):
        with self.assertRaises(ValueError):revision_value('main')
    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/'a.pyz';b=Path(d)/'b.pyz'
            ra=build(a,'b'*40);rb=build(b,'b'*40)
            self.assertEqual(ra['artifact_sha256'],rb['artifact_sha256']);self.assertEqual(a.read_bytes(),b.read_bytes())
    def test_member_check(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.pyz';r=build(p,'c'*40)
            self.assertEqual(verify_members(p,'c'*40),r['entry_count'])
            with self.assertRaisesRegex(AssertionError,'revision mismatch'):verify_members(p,'d'*40)
    def test_member_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.pyz';q=Path(d)/'tampered.pyz';build(p)
            with zipfile.ZipFile(p) as source,zipfile.ZipFile(q,'w') as dest:
                for n in source.namelist():dest.writestr(n,b'fake' if n=='adapter_lab/__init__.py' else source.read(n))
            with self.assertRaisesRegex(AssertionError,'member mismatch'):verify_members(q,'UNBOUND')
    def test_program_from_clean_copy(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'product.pyz';r=verify_package(os.environ.get('GITHUB_SHA','UNBOUND'),out)
            self.assertTrue(r['rebuild_identical']);self.assertTrue(r['isolated_launch'])
            self.assertFalse(r['installed_distribution_verified']);self.assertFalse(r['real_integration_verified'])
            self.assertEqual(r['artifact_sha256'],hashlib.sha256(out.read_bytes()).hexdigest())
            self.assertEqual(r['golden_cli_matches'],5)
if __name__=='__main__':unittest.main()
