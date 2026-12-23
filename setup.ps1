<#
.SYNOPSIS
  Cài T3 và Lab cho Codex và Claude Code trên máy này. Mặc định chỉ xem trước.
.EXAMPLE
  .\setup.ps1            # xem trước, không ghi gì
  .\setup.ps1 -Apply     # ghi
  .\setup.ps1 -Check     # kiểm bản đã cài
  .\setup.ps1 -Apply -Rebind   # chuyển từ thư mục cũ sang thư mục này
#>
[CmdletBinding()]
param(
  [switch]$Apply,
  [switch]$Check,
  [switch]$Rebind,
  [switch]$SkipCodexSkills,
  [string]$Python,
  [string]$TargetHome
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$t3 = Join-Path $root 't3'
$hostSetup = Join-Path $root 'lab\tools\host_setup.py'
if (-not $Python) {
  $command = Get-Command python -ErrorAction SilentlyContinue
  if (-not $command) { throw 'Không thấy Python. Cài Python 3.11+ hoặc truyền -Python <đường dẫn>.' }
  $Python = $command.Source
}
$env:PYTHONUTF8 = '1'

Write-Host '== Lab và con trỏ T3 cho Codex, Claude Code ==' -ForegroundColor Cyan
$mode = if ($Check) { 'check' } elseif ($Apply) { 'apply' } else { 'plan' }
$arguments = @($hostSetup, $mode, '--host', 'both')
if (-not $Check) { $arguments += @('--t3-source', $t3, '--python', $Python) }
if ($Rebind -and -not $Check) { $arguments += '--rebind' }
if ($TargetHome) { $arguments += @('--home', $TargetHome) }
& $Python @arguments
$labExit = $LASTEXITCODE

$t3Exit = 0
if (-not $Check -and -not $SkipCodexSkills) {
  Write-Host '== Skill T3 cho Codex ==' -ForegroundColor Cyan
  $installer = Join-Path $t3 'scripts\install-user.ps1'
  # -Upgrade only replaces files the installer itself wrote; local edits still conflict.
  $options = @{ Upgrade = $true }
  if ($Apply) { $options.Apply = $true }
  if ($TargetHome) { $options.TargetHome = $TargetHome }
  & $installer @options
  $t3Exit = $LASTEXITCODE
}
if (-not $Apply -and -not $Check) { Write-Host 'Đây là xem trước, chưa ghi gì. Thêm -Apply để ghi.' -ForegroundColor Yellow }
if ($labExit -or $t3Exit) { Write-Host "Cần xem lại: Lab $labExit, T3 $t3Exit" -ForegroundColor Yellow; exit 1 }
