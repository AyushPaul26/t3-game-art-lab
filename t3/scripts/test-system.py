"""Behavior checks for the Windows installer in isolated temporary homes."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
RUN=Path(tempfile.mkdtemp(prefix='t3-system-tests-')).resolve()
checks=[]
shell=shutil.which('powershell') or shutil.which('pwsh')
if not shell:raise SystemExit('PowerShell required for Windows installer tests')

def files(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file() and '.backup-' not in p.name} if root.exists() else {}

def run(command,code=0,env=None):
    r=subprocess.run(command,cwd=ROOT,capture_output=True,encoding='utf-8',errors='replace',timeout=90,env=env)
    if r.returncode!=code:
        raise AssertionError(f'{command[0]} exit {r.returncode}, expected {code}:\n{r.stdout}\n{r.stderr}')
    return r

def install(home,*flags,code=0,source=ROOT,env=None):
    args=[shell,'-NoProfile','-ExecutionPolicy','Bypass','-File',str(source/'scripts/install-user.ps1')]
    if home is not None:
        args.extend(['-TargetHome',str(home)])
    return run([*args,*flags],code,env=env)

def source_snapshot():
    return {folder:files(ROOT/folder) for folder in ['.agents','scripts','templates']}

def source_copy(destination):
    destination.mkdir(parents=True)
    for folder in ['.agents','scripts','templates']:
        shutil.copytree(ROOT/folder,destination/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for name in ['t3-manifest.json','VERSION']:
        shutil.copyfile(ROOT/name,destination/name)
    return destination

def check(name,condition):
    assert condition,name
    checks.append(name)

def main():
    home=RUN/'nhà thử nghiệm with spaces'
    install(home)
    check('installer preview creates no home',not home.exists())
    install(home,'-Apply')
    first=files(home);install(home,'-Apply')
    check('installer second apply byte-identical',first==files(home))
    receipt=json.loads((home/'.codex/t3/installation.json').read_text(encoding='utf-8'))
    manifest=json.loads((ROOT/'t3-manifest.json').read_text(encoding='utf-8'))
    expected_payload={}
    for name in manifest['skills']:
        skill=ROOT/'.agents/skills'/name
        for path in skill.rglob('*'):
            if path.is_file() and path.suffix!='.pyc' and '__pycache__' not in path.parts:
                expected_payload['skills/'+name+'/'+path.relative_to(skill).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    for role in manifest['roles']:
        expected_payload['agents/t3_'+role+'.toml']=hashlib.sha256((ROOT/'.codex/agents'/(role+'.toml')).read_bytes()).hexdigest()
    check('receipt describes every exact installed payload',receipt['files']==expected_payload and receipt['version']==(ROOT/'VERSION').read_text().strip())
    for relative in ['scripts/audit-vfx.py','scripts/collect-vfx.cs','references/optimization.md']:
        installed=home/'.agents/skills/t3-unity-vfx-shaders'/relative
        check('VFX bundled payload installed: '+relative,installed.read_bytes()==(ROOT/'.agents/skills/t3-unity-vfx-shaders'/relative).read_bytes())
    source_before=source_snapshot()
    install(ROOT,code=1)
    check('installer refuses source root as TargetHome',source_before==source_snapshot())
    install(ROOT/'.tmp',code=1)
    check('installer refuses source child as TargetHome',source_before==source_snapshot())
    # Exercise real environment resolution, in preview only: no live home mutation.
    custom_env={**os.environ,'CODEX_HOME':str(RUN/'separate-codex-home')}
    custom_preview=install(None,'-ShowRoots',env=custom_env)
    roots=json.loads(custom_preview.stdout)
    check('CODEX_HOME separate destination resolved without reading live skills',not (RUN/'separate-codex-home').exists() and Path(roots['codexHome'])==RUN/'separate-codex-home' and roots['writes']==0)
    only_codex_overlap={**os.environ,'CODEX_HOME':str(ROOT)}
    install(None,'-ShowRoots',env=only_codex_overlap,code=1)
    check('only CODEX_HOME overlap refused before any write',source_before==source_snapshot())
    nested_home=RUN/'home-with-source';nested_source=source_copy(nested_home/'src/T3')
    nested_before=files(nested_source)
    install(nested_source,'-Apply',source=nested_source,code=1)
    install(nested_source/'child','-Apply',source=nested_source,code=1)
    check('Apply overlap tests run only against an isolated copied source',files(nested_source)==nested_before)
    install(nested_home,'-Apply',source=nested_source)
    check('ordinary source clone under user home accepted',(nested_home/'.codex/t3/installation.json').is_file())
    custom=home/'.agents/skills/t3-help/SKILL.md'
    custom.write_text(custom.read_text(encoding='utf-8')+'\nUser local change\n',encoding='utf-8')
    before=files(home);install(home,'-Apply','-Upgrade',code=2)
    check('Upgrade refuses local edits without partial install',files(home)==before)
    receipt=json.loads((home/'.codex/t3/installation.json').read_text(encoding='utf-8'))
    receipt['files']['skills/t3-help/SKILL.md']='tampered-receipt'
    (home/'.codex/t3/installation.json').write_text(json.dumps(receipt),encoding='utf-8')
    before=files(home);install(home,'-Apply','-Upgrade',code=2)
    check('invalid receipt digest cannot authorize local drift',files(home)==before)
    # A local receipt is trusted metadata, not signed identity. Neither tests nor
    # docs claim protection against a person rewriting payload AND receipt hashes.
    (home/'.codex/t3/installation.json').unlink()
    before=files(home);install(home,'-Apply','-Upgrade',code=2)
    check('missing receipt keeps unknown local edits in conflict',files(home)==before)

    legacy=RUN/'legacy';legacy.mkdir()
    legacy_source=source_copy(RUN/'legacy-source')
    legacy_path=legacy_source/'templates/legacy-install.json'
    legacy_data=json.loads(legacy_path.read_text(encoding='utf-8'))
    old=b'Legacy installer test file.\n'
    legacy_data['files']['skills/t3-project-onboarding/SKILL.md']=hashlib.sha256(old).hexdigest()
    legacy_path.write_text(json.dumps(legacy_data),encoding='utf-8')
    target=legacy/'.agents/skills/t3-project-onboarding/SKILL.md';target.parent.mkdir(parents=True);target.write_bytes(old)
    install(legacy,'-Apply',source=legacy_source,code=2)
    install(legacy,'-Apply','-Upgrade',source=legacy_source)
    backups=list(target.parent.glob('SKILL.md.backup-*'))
    check('legacy upgrade backs up exact prior contents',len(backups)==1 and backups[0].read_bytes()==old)

    retired_home=RUN/'retired-home'
    retired_source=source_copy(RUN/'retired-source')
    relative=Path('.agents/skills/t3-help/references/sample.md')
    payload=b'Sample text from an earlier release.\n'
    (retired_source/relative).write_bytes(payload)
    role_file=retired_source/'.codex/agents/fixture.toml'
    role_file.parent.mkdir(parents=True)
    role_file.write_bytes(b'name = "t3_fixture"\n')
    old_manifest=retired_source/'t3-manifest.json'
    old_package=json.loads(old_manifest.read_text(encoding='utf-8'))
    old_package['roles']=['fixture']
    old_manifest.write_text(json.dumps(old_package),encoding='utf-8')
    install(retired_home,'-Apply',source=retired_source)
    retired_role=retired_home/'.codex/agents/t3_fixture.toml'
    retired_target=retired_home/relative
    retired_target.write_bytes(b'Local edit.\n')
    before=files(retired_home)
    install(retired_home,'-Apply','-Upgrade',code=2)
    check('retirement preserves edits and prevents partial install',files(retired_home)==before)
    retired_target.write_bytes(payload)
    install(retired_home,'-Upgrade')
    check('retirement preview keeps file',retired_target.read_bytes()==payload)
    install(retired_home,'-Apply','-Upgrade','-TestFailAfter','1',code=1)
    check('rollback restores retired file',retired_target.read_bytes()==payload)
    install(retired_home,'-Apply','-Upgrade')
    check('upgrading retires the exact managed file with backup',not retired_target.exists() and
          any(p.read_bytes()==payload for p in retired_target.parent.glob('sample.md.backup-*')))

    check('upgrading retires the recorded role with backup',not retired_role.exists() and
          any(p.read_bytes()==role_file.read_bytes() for p in retired_role.parent.glob('t3_fixture.toml.backup-*')))

    text_home=RUN/'outside-text';install(text_home,'-Apply')
    ag=text_home/'.codex/AGENTS.md';managed=ag.read_text(encoding='utf-8')
    prefix='My personal instructions.\n';suffix='\nUser game convention stays here.\n'
    ag.write_text(prefix+managed+suffix,encoding='utf-8')
    install(text_home,'-Apply','-Upgrade')
    check('unmanaged global text preserved exactly',ag.read_text(encoding='utf-8')==prefix+managed+suffix)
    ag.write_text(ag.read_text(encoding='utf-8').replace('## T3 Work Assistant','## T3 locally edited'),encoding='utf-8')
    before=files(text_home);install(text_home,'-Apply','-Upgrade',code=2)
    check('global managed-block drift conflicts',before==files(text_home))
    ag.write_text(managed+'<!-- T3_WORK_ASSISTANT_BEGIN -->',encoding='utf-8')
    before=files(text_home);install(text_home,'-Apply','-Upgrade',code=1)
    check('malformed markers cause zero writes',before==files(text_home))
    failed=RUN/'injected-failure'
    install(failed,'-Apply','-TestFailAfter','3',code=1)
    check('mid-install failure rolls back created files',not files(failed))
    check('no false successful receipt after rollback',not (failed/'.codex/t3/installation.json').exists())

    upgrade_home=RUN/'recover-existing';install(upgrade_home,'-Apply')
    upgrade_before=files(upgrade_home)
    new_source=source_copy(RUN/'upgrade-source')
    for relative in ['.agents/skills/t3-help/SKILL.md','.agents/skills/t3-project-onboarding/SKILL.md']:
        p=new_source/relative
        p.write_text(p.read_text(encoding='utf-8')+'\nNew source revision for recovery test.\n',encoding='utf-8')
    install(upgrade_home,'-Apply','-Upgrade','-TestFailAfter','3',source=new_source,code=1)
    check('failed upgrade restores existing files and already replaced receipt',files(upgrade_home)==upgrade_before)
    partial=install(upgrade_home,'-Apply','-Upgrade','-TestFailAfter','2','-TestRollbackFailAt','1',source=new_source,code=1)
    first=upgrade_home/'.agents/skills/t3-help/SKILL.md'
    second=upgrade_home/'.agents/skills/t3-project-onboarding/SKILL.md'
    check('rollback continues past one failed restoration',hashlib.sha256(first.read_bytes()).hexdigest()==upgrade_before[str(first.relative_to(upgrade_home))])
    check('incomplete rollback reports failed path and recovery backup','Rollback incomplete' in partial.stderr and 'recovery:' in partial.stderr and str(second) in partial.stderr)
    check('failed rollback preserves previous receipt',hashlib.sha256((upgrade_home/'.codex/t3/installation.json').read_bytes()).hexdigest()==upgrade_before[str(Path('.codex/t3/installation.json'))])

    # Windows junctions avoid requiring symlink privilege.
    junction=RUN/'junction-home';outside=RUN/'junction-destination';outside.mkdir()
    junction_result=subprocess.run(['cmd','/c','mklink','/J',str(junction),str(outside)],capture_output=True)
    if junction_result.returncode==0:
        install(junction,'-Apply',code=1)
        check('installer junction target refused',not files(outside))
    else:
        checks.append('JUNCTION TEST NOT RUN: host could not create junction')
    report={'passed':len([c for c in checks if 'NOT RUN' not in c]),'checks':checks,'evidenceRoot':str(RUN),'notVerified':['real target app/runtime','another machine','automatic skill selection']}
    (RUN/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
