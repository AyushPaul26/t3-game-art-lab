# Preview default. Upgrade never overrides unrecognized local edits.
[CmdletBinding()]
param([switch]$Apply, [switch]$Upgrade, [string]$TargetHome, [int]$TestFailAfter=0, [int]$TestRollbackFailAt=0, [switch]$ShowRoots)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$repoRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$utf8=[Text.UTF8Encoding]::new($false,$true)
function Absolute([string]$p) {
 $r=[IO.Path]::GetPathRoot($p)
 if($r -notmatch '^[A-Za-z]:[\\/]$' -and $r -notmatch '^\\\\[^\\/]+[\\/][^\\/]+[\\/]$'){throw 'Expected a fully qualified path.'}
 $p=[IO.Path]::GetFullPath($p)
 if($p.TrimEnd('\','/') -eq $r.TrimEnd('\','/')){throw 'Volume/share root is not an installation home.'};return $p
}
function PathsOverlap([string]$a,[string]$b) {
 $aa=[IO.Path]::GetFullPath($a).TrimEnd('\','/')
 $bb=[IO.Path]::GetFullPath($b).TrimEnd('\','/')
 return $aa.Equals($bb,[StringComparison]::OrdinalIgnoreCase) -or $aa.StartsWith($bb+'\',[StringComparison]::OrdinalIgnoreCase) -or $bb.StartsWith($aa+'\',[StringComparison]::OrdinalIgnoreCase)
}
function NoReparse([string]$p) {
 while($p){
  if(Test-Path -LiteralPath $p){if((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw "Reparse path refused: $p"}}
  $next=Split-Path -Parent $p;if($next -eq $p){break};$p=$next
 }
}
function Hash([byte[]]$b) {
 $sha=[Security.Cryptography.SHA256]::Create()
 try{return ([BitConverter]::ToString($sha.ComputeHash($b))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
}
function BlockHash([string]$s){return Hash ($utf8.GetBytes($s.Replace("`r`n","`n")))}
function Prop($o,[string]$k){if($null -ne $o){$p=$o.PSObject.Properties[$k];if($null -ne $p){return $p.Value}};return $null}
try {
 if($TargetHome){$userHome=Absolute $TargetHome;$codexHome=Join-Path $userHome '.codex'}else{
  $userHome=[Environment]::GetFolderPath('UserProfile')
  $codexHome=if($env:CODEX_HOME){Absolute $env:CODEX_HOME}else{Join-Path $userHome '.codex'}
 }
 $userHome=Absolute $userHome
 $codexHome=Absolute $codexHome
 $skillsRoot=Join-Path $userHome '.agents/skills'
 # A clone under UserProfile/src is valid. Compare actual write scopes, not their shared ancestor.
 $sourcePrefix=$repoRoot.TrimEnd('\','/')+'\'
 if($TargetHome -and ($userHome.Equals($repoRoot,[StringComparison]::OrdinalIgnoreCase) -or $userHome.StartsWith($sourcePrefix,[StringComparison]::OrdinalIgnoreCase))){throw 'TargetHome must not be the T3 source or its child.'}
 if((PathsOverlap $repoRoot $skillsRoot) -or (PathsOverlap $repoRoot $codexHome)){throw 'Installation destination overlaps the T3 source root; choose a separate home.'}
 if(($TestFailAfter -or $TestRollbackFailAt) -and -not $TargetHome){throw 'Failure injection requires a fake TargetHome.'}
 NoReparse $userHome;NoReparse $codexHome
 if($ShowRoots){
  [ordered]@{sourceRoot=$repoRoot;userHome=$userHome;skillsRoot=$skillsRoot;codexHome=$codexHome;writes=0}|ConvertTo-Json
  exit 0
 }
 $manifest=Get-Content -LiteralPath (Join-Path $repoRoot 't3-manifest.json') -Raw|ConvertFrom-Json
 $legacy=Get-Content -LiteralPath (Join-Path $repoRoot 'templates/legacy-install.json') -Raw|ConvertFrom-Json
 $version=(Get-Content -LiteralPath (Join-Path $repoRoot $manifest.version_file) -Raw).Trim()
 $receiptPath=Join-Path $codexHome 't3/installation.json';NoReparse $receiptPath
 $receipt=if(Test-Path -LiteralPath $receiptPath){Get-Content -LiteralPath $receiptPath -Raw|ConvertFrom-Json}else{$null}
 if($receipt -and (Prop $receipt 'schema') -ne 1){throw 'Unknown receipt schema.'}
 $files=[Collections.Generic.List[object]]::new()
 foreach($name in $manifest.skills){
  if($name -notmatch '^t3-[a-z0-9-]+$'){throw 'Invalid manifest skill name.'}
  $sourceDir=Join-Path $repoRoot ".agents/skills/$name"
  if(-not(Test-Path -LiteralPath (Join-Path $sourceDir 'SKILL.md'))){throw "Missing skill: $name"}
  foreach($source in Get-ChildItem -LiteralPath $sourceDir -Recurse -File){
   NoReparse $source.FullName
   if($source.Name -like '*.pyc' -or $source.FullName -match '[\\/]__pycache__[\\/]'){continue}
   $relative=$source.FullName.Substring($sourceDir.Length).TrimStart('\','/').Replace('\','/')
   $files.Add(@{key="skills/$name/$relative";source=$source.FullName;destination=(Join-Path $userHome ".agents/skills/$name/$relative")})
  }
 }
 foreach($role in $manifest.roles){
  if($role -notmatch '^[a-z_]+$'){throw 'Invalid manifest role name.'}
  $files.Add(@{key="agents/t3_$role.toml";source=(Join-Path $repoRoot ".codex/agents/$role.toml");destination=(Join-Path $codexHome "agents/t3_$role.toml")})
 }
 $changes=[Collections.Generic.List[object]]::new();$conflicts=[Collections.Generic.List[string]]::new();$hashes=[ordered]@{}
 foreach($file in $files){
  $bytes=[IO.File]::ReadAllBytes($file.source);$desired=Hash $bytes;$hashes[$file.key]=$desired;NoReparse $file.destination
  $before=if(Test-Path -LiteralPath $file.destination){[IO.File]::ReadAllBytes($file.destination)}else{$null}
  if($null -ne $before){
   $current=Hash $before
   if($current -eq $desired){Write-Output "unchanged: $($file.key)";continue}
   $recorded=Prop (Prop $receipt 'files') $file.key;$old=Prop $legacy.files $file.key
   if($current -ne $recorded -and $current -ne $old){$conflicts.Add("unknown/locally edited file: $($file.key)");continue}
   if(-not $Upgrade){$conflicts.Add("known update requires -Upgrade: $($file.key)");continue}
  }
  $changes.Add(@{path=$file.destination;bytes=$bytes;before=$before});Write-Output "would install/update: $($file.key)"
 }
 $previousFiles=Prop $receipt 'files'
 if($null -ne $previousFiles){
  foreach($entry in $previousFiles.PSObject.Properties){
   if($hashes.Contains($entry.Name)){continue}
   if($entry.Name -cmatch '^skills/(t3-[a-z0-9-]+)((?:/[A-Za-z0-9_-](?:[A-Za-z0-9._-]*[A-Za-z0-9_-])?)+)$'){
    $destination=Join-Path $skillsRoot ($Matches[1]+$Matches[2])
   }elseif($entry.Name -cmatch '^agents/t3_[a-z_]+\.toml$'){
    $destination=Join-Path $codexHome $entry.Name
   }else{throw "Invalid installed path in receipt: $($entry.Name)"}
   NoReparse $destination
   if(-not(Test-Path -LiteralPath $destination)){continue}
   $before=[IO.File]::ReadAllBytes($destination)
   if((Hash $before) -cne $entry.Value){$conflicts.Add("locally edited retired file: $($entry.Name)");continue}
   if(-not $Upgrade){$conflicts.Add("retired file requires -Upgrade: $($entry.Name)");continue}
   $changes.Add(@{path=$destination;bytes=$null;before=$before})
   Write-Output "would remove: $($entry.Name)"
  }
 }
 $agentsPath=Join-Path $codexHome 'AGENTS.md';NoReparse $agentsPath
 $agentsBytes=if(Test-Path -LiteralPath $agentsPath){[IO.File]::ReadAllBytes($agentsPath)}else{$null}
 $agentsText=if($null -ne $agentsBytes){$utf8.GetString($agentsBytes)}else{''}
 if($agentsText.IndexOf([char]0) -ge 0){throw 'AGENTS.md must be UTF-8, not UTF-16.'}
 $begin='<!-- T3_WORK_ASSISTANT_BEGIN -->';$end='<!-- T3_WORK_ASSISTANT_END -->'
 $starts=[regex]::Matches($agentsText,[regex]::Escape($begin));$ends=[regex]::Matches($agentsText,[regex]::Escape($end))
 if($starts.Count -ne $ends.Count -or $starts.Count -gt 1 -or ($starts.Count -eq 1 -and $ends[0].Index -le $starts[0].Index)){throw 'Malformed/duplicate T3 markers; no files written.'}
 $nl=if($agentsText.Contains("`r`n")){"`r`n"}else{"`n"}
 $block=(Get-Content -LiteralPath (Join-Path $repoRoot 'templates/global-instructions.md') -Raw -Encoding UTF8).TrimEnd().Replace("`r`n","`n").Replace("`n",$nl)
 $bh=BlockHash $block
 if($starts.Count -eq 1){
  $first=$starts[0].Index;$last=$ends[0].Index+$end.Length;$oldBlock=$agentsText.Substring($first,$last-$first);$oldHash=BlockHash $oldBlock
  if($oldHash -ne $bh){
   $known=$oldHash -eq (Prop $receipt 'globalBlockHash') -or $legacy.globalBlockHashes -contains $oldHash
   if(-not $known){$conflicts.Add('managed global block has unrecognized local edits')}
   elseif(-not $Upgrade){$conflicts.Add('known global block update requires -Upgrade')}
  }
  $newAgents=$agentsText.Substring(0,$first)+$block+$agentsText.Substring($last)
 }else{$separator=if($agentsText.Length){$nl+$nl}else{''};$newAgents=$agentsText+$separator+$block+$nl}
 if($newAgents -cne $agentsText){$changes.Add(@{path=$agentsPath;bytes=$utf8.GetBytes($newAgents);before=$agentsBytes});Write-Output 'would update: managed T3 instructions; outside text preserved'}
 if($conflicts.Count){$conflicts|ForEach-Object{Write-Output "CONFLICT: $_"};Write-Output 'No files changed.';exit 2}
 # This is a locally trusted change record, not tamper-proof identity. Local edits to both
 # receipt and payload are outside this drift-detection contract; no signing is implied.
 $newReceipt=[ordered]@{schema=1;version=$version;sourceRoot=$repoRoot;files=$hashes;globalBlockHash=$bh}
 $rb=$utf8.GetBytes(($newReceipt|ConvertTo-Json -Depth 8)+"`n")
 $prior=if(Test-Path -LiteralPath $receiptPath){[IO.File]::ReadAllBytes($receiptPath)}else{$null}
 if($null -eq $prior -or (Hash $prior) -ne (Hash $rb)){$changes.Add(@{path=$receiptPath;bytes=$rb;before=$prior});Write-Output 'would update: T3 installation receipt'}
 if(-not $Apply){Write-Output "Preview: $($changes.Count) writes planned. Use -Apply to write.";exit 0}
 $written=[Collections.Generic.List[object]]::new()
 try{
  foreach($change in $changes){
   NoReparse $change.path
   $actual=if(Test-Path -LiteralPath $change.path){[IO.File]::ReadAllBytes($change.path)}else{$null}
   if(($null -eq $actual) -ne ($null -eq $change.before) -or ($null -ne $actual -and (Hash $actual) -ne (Hash $change.before))){throw 'Target changed after preflight.'}
   New-Item -ItemType Directory -Force -Path (Split-Path -Parent $change.path)|Out-Null
   if($null -ne $change.before){
    $backup=$change.path+'.backup-'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)
    [IO.File]::WriteAllBytes($backup,$change.before);$change['backup']=$backup;Write-Output "backup: $backup"
   }
   $written.Add($change)
   if($null -eq $change.bytes){
    Remove-Item -LiteralPath $change.path -Force
    Write-Output "removed: $($change.path)"
   }else{
    [IO.File]::WriteAllBytes($change.path,$change.bytes)
    Write-Output "installed: $($change.path)"
   }
   if($TestFailAfter -gt 0 -and $written.Count -ge $TestFailAfter){throw 'Injected fake-home failure.'}
  }
 }catch{
  $originalFailure=$_.Exception.Message
  $recoveryFailures=[Collections.Generic.List[string]]::new();$undoCount=0
  for($i=$written.Count-1;$i -ge 0;$i--){
   $undo=$written[$i];$undoCount++
   try{
    NoReparse $undo.path
    if($TestRollbackFailAt -gt 0 -and $undoCount -eq $TestRollbackFailAt){throw 'Injected fake-home rollback failure.'}
    if($null -ne $undo.before){[IO.File]::WriteAllBytes($undo.path,$undo.before)}elseif(Test-Path -LiteralPath $undo.path){Remove-Item -LiteralPath $undo.path -Force}
   }catch{
    $recoveryHint=if($undo.ContainsKey('backup')){$undo.backup}else{'new file; no previous contents'}
    $recoveryFailures.Add("$($undo.path) | recovery: $recoveryHint | $($_.Exception.Message)")
   }
  }
  if($recoveryFailures.Count){throw ("Install failed: $originalFailure. Rollback incomplete for: "+($recoveryFailures -join '; '))}
  throw "Install failed: $originalFailure. All written file contents rolled back."
 }
 if(Test-Path -LiteralPath (Join-Path $codexHome 'AGENTS.override.md')){Write-Output 'NOTE: override exists; verify active instructions in a new chat.'}
 Write-Output "Install complete: T3 $version, $($changes.Count) writes. No user config changes.";exit 0
}catch{
 # Console output preserves copyable recovery paths; Write-Error wraps them in PS5.
 [Console]::Error.WriteLine($_.Exception.Message)
 exit 1
}
