"""Optional CI fixture contract: send actual synthetic CLI stdout to exact JS viewer, never log input."""
import os
import subprocess

def assert_metadata_contract(test, report, engine, reject=False):
    if os.environ.get("OPENLAB_METADATA_CONTRACT") != "1":
        return
    result = subprocess.run(["node","--input-type=module","-e", """
import fs from 'node:fs';
import {inspectMetadata} from './web/lib/metadata-viewer.mjs';
const [engine,reject]=process.argv.slice(1);
let r;
try{r=inspectMetadata(fs.readFileSync(0,'utf8'));}catch(e){if(reject==='1'){process.exit(0)};console.error('Synthetic metadata viewer rejected actual CLI report');process.exit(2)}
if(reject==='1'||r.engine!==engine||(!r.metadata.length&&!r.aggregates.length)){console.error('Synthetic metadata viewer contract mismatch');process.exit(3)}
""",engine,"1" if reject else "0"],input=report,capture_output=True,text=True,timeout=10)
    test.assertEqual(result.returncode,0,result.stderr)
