<#
.SYNOPSIS
  Start (or confirm) the local dcc-mcp-speedtree service on a fixed port.

.DESCRIPTION
  Antigravity connects through mcp_config.json "serverUrl" (Streamable HTTP),
  so the service must be running before the client connects or refreshes.
  The adapter has no stdio transport. Run this from an agent with IsDaemon or
  in a separate terminal; it blocks while the service runs.

  Defaults reflect the 2026-11 install on this machine; override per machine.
#>
param(
    [string]$AdapterRoot = "$env:USERPROFILE\Documents\git\dcc-mcp-speedtree",
    [string]$Executable = 'C:\Program Files\SpeedTree\SpeedTree Cinema v9.3.0\win64\SpeedTree_Modeler_Cinema.exe',
    [string]$ModelerVersion = '9.3.0',
    [int]$Port = 18765
)

$ErrorActionPreference = 'Stop'
$exe = Join-Path $AdapterRoot '.venv\Scripts\dcc-mcp-speedtree.exe'
if (-not (Test-Path $exe)) { throw "Adapter not installed: $exe (see references/install.md)" }
if (-not (Test-Path $Executable)) { throw "SpeedTree Modeler not found: $Executable" }

$busy = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($busy) {
    $owner = Get-Process -Id $busy[0].OwningProcess -ErrorAction SilentlyContinue
    Write-Output "Port $Port already listening (PID $($busy[0].OwningProcess) $($owner.ProcessName)); not starting another instance."
    exit 0
}

$env:DCC_MCP_SPEEDTREE_EXECUTABLE = $Executable
$env:PYTHONIOENCODING = 'utf-8'
Write-Output "Starting dcc-mcp-speedtree on http://127.0.0.1:$Port/mcp"
& $exe --port $Port --version $ModelerVersion
