"""Focused Core portability gate checks in a separate temporary directory."""
import importlib.util
import json
from pathlib import Path
import tempfile

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('portable',ROOT/'scripts/check-portable.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
run=Path(tempfile.mkdtemp(prefix='t3-portable-')).resolve()
manifest={'portable_files':['t3-manifest.json','README.md']}
(run/'t3-manifest.json').write_text(json.dumps(manifest),encoding='utf-8')
(run/'README.md').write_text('Owned portable workflow.\n',encoding='utf-8')
paths=['t3-manifest.json','README.md']
assert module.check(run,paths)['passed']
assert not module.check(run,paths+['company/brief.md'])['passed']
assert not module.check(run,paths+['.codex/auth.json'])['passed']
assert not module.check(run,paths+['.agents/skills/example/asset.png'])['passed']
(run/'README.md').write_text('Local: '+chr(68)+':/Projects/private-game',encoding='utf-8')
assert not module.check(run,paths)['passed']
(run/'README.md').write_text('key='+'sk-'+'a'*35,encoding='utf-8')
assert not module.check(run,paths)['passed']
(run/'README.md').write_bytes(b'\x00\xffbinary')
assert not module.check(run,paths)['passed']
print(json.dumps({'passed':7,'scope':'allowlist, company/auth/asset exclusion, local path, credential pattern, binary rejection'}))
