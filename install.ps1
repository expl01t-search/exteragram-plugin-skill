# Thin wrapper: python install.py <args>. Examples:
#   .\install.ps1                                  (Claude Code, Codex, ~/.agents)
#   .\install.ps1 --project C:\dev\my-plugin all   (rule files for every tool)
#   .\install.ps1 --list
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
if (-not $py) { throw "Python 3.8+ is required (python.org)." }
& $py.Source (Join-Path $PSScriptRoot "install.py") @args
exit $LASTEXITCODE
