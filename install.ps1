# Surfaceo installer for Windows (PowerShell). Creates an isolated venv and adds the CLI + MCP server to your user PATH.
$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path

$Py = $null
foreach ($c in @("py -3", "python", "python3")) {
    try {
        $parts = $c.Split(" ")
        $exe = $parts[0]; $rest = $parts[1..($parts.Length - 1)]
        $ok = & $exe @rest -c "import sys; print(sys.version_info >= (3,10))" 2>$null
        if ($ok -eq "True") { $Py = $c; break }
    } catch {}
}
if (-not $Py) { Write-Error "Python 3.10+ is required. Install it from https://www.python.org/downloads/ (tick 'Add to PATH')."; exit 1 }

$Venv = if ($env:SURFACEO_HOME) { $env:SURFACEO_HOME } else { Join-Path $HOME ".surfaceo\venv" }
Write-Host "-> Creating virtual environment at $Venv"
$parts = $Py.Split(" "); $exe = $parts[0]; $rest = $parts[1..($parts.Length - 1)]
& $exe @rest -m venv $Venv
$VPy = Join-Path $Venv "Scripts\python.exe"
& $VPy -m pip install --quiet --upgrade pip
& $VPy -m pip install --quiet -e "$Here[mcp]"

$Scripts = Join-Path $Venv "Scripts"
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($UserPath -notlike "*$Scripts*") {
    [Environment]::SetEnvironmentVariable("Path", "$UserPath;$Scripts", "User")
    Write-Host "-> Added $Scripts to your user PATH (open a new terminal to use it)"
}
$env:Path = "$env:Path;$Scripts"
Write-Host ("OK: " + (& (Join-Path $Scripts "surfaceo.exe") --version))
Write-Host ""
Write-Host "Next:"
Write-Host "  surfaceo audit https://example.com --summary"
Write-Host "  Claude Code: /plugin marketplace add yawarabbassss/surfaceo-ai-seo-agent  then  /plugin install surfaceo@surfaceo"
Write-Host "  Other MCP clients: add {`"command`": `"surfaceo-mcp`"} - see docs\clients.md"
