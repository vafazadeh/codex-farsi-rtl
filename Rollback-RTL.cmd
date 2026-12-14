@echo off
setlocal
set "PYTHONUTF8=1"
set "CODEX_RTL_KIT=%~dp0"
set "CODEX_RTL_ACTION=rollback"
if not exist "%~dp0portable.py" (
  echo Extract the entire ZIP into a normal folder first.
  pause
  exit /b 1
)
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $python=$null; $candidates=@(); foreach($pkg in @(Get-AppxPackage -Name 'OpenAI.CodexPrimaryRuntime*' -ErrorAction SilentlyContinue | Sort-Object Version -Descending)){ $candidates+=Join-Path $pkg.InstallLocation 'dependencies\python\python.exe' }; $candidates+=@(Get-Command python.exe -All -CommandType Application -ErrorAction SilentlyContinue | ForEach-Object { $_.Source }); foreach($candidate in @($candidates | Select-Object -Unique)){ if($candidate -isnot [string] -or -not $candidate -or $candidate -like '*\Microsoft\WindowsApps\python.exe' -or -not (Test-Path -LiteralPath $candidate -PathType Leaf)){continue}; try { & $candidate -c 'import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 1)' 2>$null; if($LASTEXITCODE -eq 0){$python=[string]$candidate;break} } catch {continue} }; if(-not $python){Write-Host 'Python 3.11+ was not found. Open the official Codex app once so its runtime is installed, or install Python.';exit 1}; Write-Host ('Using Python: ' + $python); & $python (Join-Path $env:CODEX_RTL_KIT 'portable.py') $env:CODEX_RTL_ACTION; exit $LASTEXITCODE"
if errorlevel 1 (
  pause
  exit /b 1
)
pause

