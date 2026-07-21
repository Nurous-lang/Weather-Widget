Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$pythonCandidates = @(
    'python',
    'py',
    'python3'
)

foreach ($candidate in $pythonCandidates) {
    $command = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($command) {
        & $command.Source main.py --demo --city 'Test City'
        exit $LASTEXITCODE
    }
}

$storePython = Join-Path $env:LOCALAPPDATA 'Microsoft\WindowsApps\python.exe'
if (Test-Path $storePython) {
    & $storePython main.py --demo --city 'Test City'
    exit $LASTEXITCODE
}

Write-Host 'Python was not found. Install Python from https://www.python.org/downloads/windows/ and make sure it is added to PATH.' -ForegroundColor Red
Read-Host 'Press Enter to exit'
exit 1
