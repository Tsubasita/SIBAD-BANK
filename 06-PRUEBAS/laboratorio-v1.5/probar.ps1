$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force evidencias | Out-Null
$f="evidencias\fdw-$(Get-Date -Format yyyyMMdd-HHmmss).txt"
Get-Content -Raw pruebas.sql | docker compose exec -T core psql -X -v ON_ERROR_STOP=1 -U lab_admin -d lab | Tee-Object -FilePath $f
if ($LASTEXITCODE -ne 0) {throw 'Pruebas SQL fallidas'}
Write-Host "Evidencia: $f"
docker compose run --rm --no-deps app python app.py check | Tee-Object -FilePath $f -Append
if ($LASTEXITCODE -ne 0) {throw 'Pruebas TLS/RBAC/replicacion fallidas'}
docker compose run --rm --no-deps app python app.py status | Tee-Object -FilePath $f -Append
if ($LASTEXITCODE -ne 0) {throw 'Estado DTM fallido'}
