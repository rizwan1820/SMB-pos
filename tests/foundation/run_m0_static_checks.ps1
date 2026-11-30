$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonPath = Join-Path $repoRoot '.venv\Scripts\python.exe'
$frontendPath = Join-Path $repoRoot 'frontend'

if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Repository Python venv is missing' }
if (-not (Test-Path -LiteralPath (Join-Path $frontendPath 'node_modules\eslint\bin\eslint.js'))) { throw 'Installed frontend ESLint is missing' }
if (-not (Test-Path -LiteralPath (Join-Path $frontendPath 'node_modules\typescript\bin\tsc'))) { throw 'Installed frontend TypeScript is missing' }

Push-Location $repoRoot
try {
    & $pythonPath -m pip check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    & $pythonPath -m unittest discover -s tests/foundation -p test_m0_guard.py -v
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    & $pythonPath -c "import ast; from pathlib import Path; paths=list(Path('app').rglob('*.py'))+list(Path('migrations').rglob('*.py'))+list(Path('tests/foundation').glob('*.py')); [ast.parse(p.read_text(encoding='utf-8')) for p in paths]; print('Python syntax PASS:',len(paths),'files')"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Push-Location $frontendPath
    try {
        & node node_modules/eslint/bin/eslint.js .
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

        & node node_modules/typescript/bin/tsc --noEmit --incremental false
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    finally { Pop-Location }
}
finally { Pop-Location }

Write-Output 'M0 static gate PASS (database, browser, build and CI checks are separate)'
