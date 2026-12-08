$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force evidencias | Out-Null
$f="evidencias\fdw-$(Get-Date -Format yyyyMMdd-HHmmss).txt"
Get-Content -Raw pruebas.sql | docker compose exec -T core psql -X -v ON_ERROR_STOP=1 -U lab_admin -d lab | Tee-Object -FilePath $f
if ($LASTEXITCODE -ne 0) {throw 'Pruebas SQL fallidas'}
Write-Host "Evidencia: $f"
