# One command on Windows: powershell -ExecutionPolicy Bypass -File run.ps1
Set-Location $PSScriptRoot
if (-not (Test-Path .venv)) { python -m venv .venv }
$py = ".venv\Scripts\python.exe"
& $py -m pip install -q -r requirements.txt
if ($LASTEXITCODE) { exit 1 }
if (Get-Command npm -ErrorAction SilentlyContinue) {
  Push-Location frontend; npm ci --silent; if (-not $LASTEXITCODE) { npm run build }; Pop-Location
} else { Write-Warning "Node not found: serving the classic page" }
if (Test-Path data\processed\posts.csv) {
  $env:DATA_DIR = "data"
  if (-not (Test-Path data\model\intel.joblib)) { & $py -m ml.train }
} else { $env:DATA_DIR = "data_demo"; & $py -m app.demo }
if ($LASTEXITCODE) { exit 1 }
& $py -m uvicorn app.server:app --host 127.0.0.1 --port 8000
