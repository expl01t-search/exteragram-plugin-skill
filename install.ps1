param(
    [ValidateSet("all", "claude", "codex", "agents")]
    [string]$Target = "all"
)

$ErrorActionPreference = "Stop"
$src = Join-Path $PSScriptRoot "skills\exteragram-plugin"
if (-not (Test-Path (Join-Path $src "SKILL.md"))) { throw "SKILL.md not found in $src" }

$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$targets = @{
    claude = Join-Path $HOME ".claude\skills"
    codex  = Join-Path $codexHome "skills"
    agents = Join-Path $HOME ".agents\skills"
}
$selected = if ($Target -eq "all") { $targets.Keys } else { @($Target) }

foreach ($name in $selected) {
    $dest = Join-Path $targets[$name] "exteragram-plugin"
    New-Item -ItemType Directory -Force $targets[$name] | Out-Null
    if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
    Copy-Item $src $dest -Recurse
    Write-Host "installed for $name -> $dest"
}
