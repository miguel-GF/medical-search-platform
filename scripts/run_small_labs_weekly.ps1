# Backup weekly run of small-lab evidence capture on this computer (Windows Task Scheduler).
# GitHub Actions runs on Sundays; this run skips sources captured in the last 5 days.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONIOENCODING = 'utf-8'
$artifacts = Join-Path $root 'collectors\artifacts\weekly-small-labs'
New-Item -ItemType Directory -Force $artifacts | Out-Null
$log = Join-Path $artifacts ('run-' + (Get-Date -Format 'yyyyMMdd-HHmm') + '.log')
& (Join-Path $root 'collectors\.venv\Scripts\python.exe') -m pruevia_collectors.weekly_small_labs --artifact-root $artifacts --skip-recent-days 5 *> $log
exit $LASTEXITCODE
