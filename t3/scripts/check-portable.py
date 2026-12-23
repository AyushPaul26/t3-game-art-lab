"""Check the explicit Core file allowlist; never packages local/game/company state."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]

def unsafe_link(path: Path) -> bool:
    for p in (path,*path.parents):
        try:
            s=p.lstat()
        except FileNotFoundError:
            continue
        if p.is_symlink() or getattr(s,'st_file_attributes',0)&1024:
            return True
    return False

def check(root: Path, paths: list[str] | None=None) -> dict:
    manifest_path=root/'t3-manifest.json'
    if unsafe_link(manifest_path):
        return {'passed':False,'errors':['unsafe manifest path'],'fileCount':0}
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    allowed=set(manifest['portable_files'])
    errors=[]
    for name in allowed:
        p=PurePosixPath(name)
        if p.is_absolute() or '..' in p.parts or '\\' in name:
            errors.append(f'invalid allowlist path: {name}')
    if paths is None:
        result=subprocess.run(['git','-C',str(root),'ls-files','-co','--exclude-standard','-z'],capture_output=True,check=True)
        paths=result.stdout.decode('utf-8').rstrip('\0').split('\0')
    candidates=set(paths)-{''}
    for name in sorted(candidates-allowed):
        errors.append(f'unlisted file: {name}')
    for name in sorted(allowed):
        p=root/name
        if unsafe_link(p):
            errors.append(f'unsafe link/reparse: {name}')
            continue
        if not p.is_file():
            errors.append(f'missing allowed file: {name}')
            continue
        try:
            data=p.read_text(encoding='utf-8-sig')
        except (UnicodeError,OSError):
            errors.append(f'not readable UTF-8 Core text: {name}')
            continue
        if re.search(r'(?i)\b[a-z]:[/\\]+(?:Users|Projects|My Drive)[/\\]+',data):
            errors.append(f'machine-specific absolute path: {name}')
        if re.search(r'\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}',data):
            errors.append(f'possible credential: {name}')
    return {'passed':not errors,'fileCount':len(allowed),'errors':errors,
            'scope':'explicit Core text allowlist; local state/cache/game assets excluded',
            'limit':'does not establish copyright/company permission or detect every secret'}

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    args=parser.parse_args()
    try:
        report=check(args.root)
        print(json.dumps(report,ensure_ascii=False,indent=2))
        raise SystemExit(0 if report['passed'] else 1)
    except (OSError,ValueError,subprocess.CalledProcessError) as error:
        print(json.dumps({'passed':False,'error':str(error)},ensure_ascii=False));raise SystemExit(1)
