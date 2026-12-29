import unittest
import tempfile
from pathlib import Path
from tools.release_preflight import static_assets,validate_public_config,validate_local_compose,validate_brand_links,run,PreflightError

ROOT=Path(__file__).resolve().parents[2]
class PreflightTests(unittest.TestCase):
    def test_actual_source_baseline_and_deterministic_manifest(self):
        a=run(ROOT); b=run(ROOT)
        self.assertEqual(a,b)
        self.assertTrue(any(x["path"]=="lab/index.html" for x in a["public_assets"]))
        self.assertEqual(len(a["dependency_file_hashes"]),4)
    def test_canonical_links_and_removed_hostname_refusal(self):
        readme="https://openlab.nsnrfuture.com/ https://github.com/navneetnsnrfuture/OpenLab.git"
        html='<link rel="canonical" href="https://openlab.nsnrfuture.com/lab">'
        validate_brand_links(readme,html,["Current source."])
        for old in ("https://open."+"nsnrfuture.com/lab","https://github.com/navneetnsnrfuture/"+"OpenCostLab"):
            with self.assertRaises(PreflightError): validate_brand_links(readme,html,[old])
        with self.assertRaises(PreflightError): validate_brand_links(readme,html.replace("openlab.","open."))
    def test_public_config_rejects_policy_widening_and_runtime(self):
        c=(ROOT/"public-lab/vercel.json").read_text()
        validate_public_config(c)
        for altered in (c.replace("https://api.github.com","*"),c.replace("script-src 'self'","script-src 'self' 'unsafe-eval'"),c[:-2]+',"rewrites":[]}'):
            with self.assertRaises(PreflightError): validate_public_config(altered)
    def test_local_exposure_changes_fail(self):
        c=(ROOT/"compose.yaml").read_text()
        validate_local_compose(c)
        for altered in (c.replace("127.0.0.1:3000:3000","0.0.0.0:3000:3000"),c.replace('expose: ["8000"]','ports: ["8000:8000"]')):
            with self.assertRaises(PreflightError): validate_local_compose(altered)
    def test_public_hidden_marker_and_oversized_files(self):
        with tempfile.TemporaryDirectory() as root:
            base=Path(root)/"public-lab/lab";base.mkdir(parents=True)
            (base/"index.html").write_text("<html>sample</html>")
            self.assertEqual(len(static_assets(Path(root))),1)
            bad=base/".env";bad.write_text("SECRET=fixture")
            with self.assertRaises(PreflightError): static_assets(Path(root))
            bad.unlink(); bad=base/"bad.js";bad.write_text("-----BEGIN "+"PRIVATE KEY-----")
            with self.assertRaises(PreflightError): static_assets(Path(root))
            bad.unlink();bad=base/"huge.js";bad.write_bytes(b"x"*(2*1024*1024+1))
            with self.assertRaises(PreflightError): static_assets(Path(root))
    def test_symlink_public_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            base=Path(root)/"public-lab/lab";base.mkdir(parents=True)
            (base/"index.html").write_text("sample");(base/"alias.js").symlink_to(base/"index.html")
            with self.assertRaises(PreflightError): static_assets(Path(root))
