$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
function Check { if ($LASTEXITCODE -ne 0) { throw "Comando fallido: $LASTEXITCODE" } }
function Secret { $b=New-Object byte[] 24; $r=[Security.Cryptography.RandomNumberGenerator]::Create(); $r.GetBytes($b); $r.Dispose(); [BitConverter]::ToString($b).Replace('-','').ToLowerInvariant() }
docker info --format '{{.ServerVersion}}'; Check
if (-not (Test-Path .env)) { @("LAB_PASSWORD=$(Secret)","FDW_PASSWORD=$(Secret)","DTM_PASSWORD=$(Secret)","REPL_PASSWORD=$(Secret)","WEB_PASSWORD=$(Secret)") | Set-Content -Encoding ascii .env }
$p=((Get-Content .env | Where-Object {$_ -like 'FDW_PASSWORD=*'}) -split '=',2)[1]
if ($p -notmatch '^[a-f0-9]{48}$') {throw 'FDW_PASSWORD invalida'}
docker compose config --quiet; Check
docker compose build; Check
docker compose up -d --wait --wait-timeout 240 core atm movil; Check
docker compose run --rm --no-deps app python app.py setup; Check
foreach ($n in @('atm','movil')) {
  "ALTER ROLE fdw_lector PASSWORD '$p';" | docker compose exec -T $n psql -X -v ON_ERROR_STOP=1 -U lab_admin -d lab; Check
}
Get-Content -Raw configurar.sql | docker compose exec -T core psql -X -v ON_ERROR_STOP=1 -v "fdw_password=$p" -U lab_admin -d lab; Check
docker compose up -d app; Check
docker compose ps; Check
Write-Host 'Laboratorio listo. Ejecute probar.ps1.' -ForegroundColor Green
