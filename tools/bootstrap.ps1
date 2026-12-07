# Bootstrap launcher for `todoc` on native Windows: provision deps in .venv
# (once) and run the CLI. Works in a clean clone.
#
# Usage: tools\bootstrap.ps1 [-Setup] <todoc args...>
#   -Setup   only provision (create venv, install deps) and print the version.
#
# Env: TODOC_NO_AUTO_SETUP=1 - do not auto-install; fail if deps are missing.
#
# Exit code mirrors the todoc process exit code.

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$RootDir = Split-Path -Parent $ScriptDir
$Venv = Join-Path $RootDir ".venv"
$VenvPy = Join-Path $Venv "Scripts\python.exe"

$SetupOnly = $false
if ($args.Count -gt 0 -and $args[0] -eq "-Setup") {
    $SetupOnly = $true
    $args = $args[1..($args.Count - 1)]
}

function Get-SystemPython {
    $c = Get-Command python -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
    $c3 = Get-Command python3 -ErrorAction SilentlyContinue
    if ($c3) { return $c3.Source }
    throw "todoc: no python interpreter found"
}

function Invoke-Provision {
    $sys = Get-SystemPython
    if (-not (Test-Path $VenvPy)) {
        & $sys -m venv $Venv
    }
    $skillPkg = Join-Path $RootDir "packages\skill-manager"
    $project = "$RootDir[dev]"
    & $VenvPy -m pip install -e $skillPkg -e $project
}

if ($SetupOnly) {
    Invoke-Provision
    & $VenvPy -m todoc --version
    exit 0
}

$hasDeps = $false
if (Test-Path $VenvPy) {
    & $VenvPy -c "import click, pathspec, jsonschema, markdown_it" 2>$null
    $hasDeps = ($LASTEXITCODE -eq 0)
}
if (-not $hasDeps) {
    if ($env:TODOC_NO_AUTO_SETUP -eq "1") {
        Write-Error "todoc: dependencies missing; run: tools\bootstrap.ps1 -Setup"
        exit 127
    }
    Invoke-Provision
}

$env:PYTHONPATH = "$RootDir\src;$RootDir\packages\skill-manager\src"
& $VenvPy -m todoc @args
exit $LASTEXITCODE