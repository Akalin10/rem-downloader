$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$venv = Join-Path $PSScriptRoot '.venv'
$python = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        foreach ($tag in '-3.13','-3.12','-3.11','-3.10') {
            if (Test-Path -LiteralPath $python) { break }
            $probe = & $launcher.Source $tag -c 'import sys; print(sys.executable)' 2>$null
            if ($LASTEXITCODE -eq 0 -and $probe -and (Test-Path -LiteralPath $probe)) {
                & $probe -m venv $venv
            }
        }
    }
    if (-not (Test-Path -LiteralPath $python)) {
        $command = Get-Command python.exe -ErrorAction SilentlyContinue
        if (-not $command) { throw 'Python 3.10–3.13 is required.' }
        & $command.Source -c 'import sys; sys.exit(not ((3,10) <= sys.version_info[:2] <= (3,13)))'
        if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.10–3.13 before setup.' }
        & $command.Source -m venv $venv
    }
}
& $python -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'GUI dependencies could not be installed.' }