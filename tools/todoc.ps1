# Windows launcher for `todoc`: delegate to the bootstrap provisioning launcher,
# which ensures .venv + deps and then runs the CLI.
#
# Usage: tools\todoc.ps1 <todoc args...>
# Exit code mirrors the todoc process exit code.

$ErrorActionPreference = "Stop"

& (Join-Path $PSScriptRoot "bootstrap.ps1") @args
exit $LASTEXITCODE