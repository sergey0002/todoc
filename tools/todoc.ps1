# Windows launcher for `todoc`: locate a Python with the project's deps and
# run the CLI in one command, without manual environment setup.
#
# Usage: tools\todoc.ps1 <todoc args...>
# Exit code mirrors the todoc process exit code.

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$RootDir = Split-Path -Parent $ScriptDir

# Prefer the project virtualenv, fall back to python on PATH.
$Python = $null
$VenvPython = Join-Path $RootDir ".venv\Scripts\python.exe"
if (Test-Path $VenvPython) {
    $Python = $VenvPython
} else {
    $Python = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $Python) {
        $Python = (Get-Command python3 -ErrorAction SilentlyContinue).Source
    }
}
if (-not $Python) {
    Write-Error "todoc: no python interpreter found"
    exit 127
}

# Make the package importable from src/.
$env:PYTHONPATH = Join-Path $RootDir "src"

& $Python -m todoc @args
exit $LASTEXITCODE
