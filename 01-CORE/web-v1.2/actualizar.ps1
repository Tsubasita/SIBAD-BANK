$ErrorActionPreference = 'Stop'
 Set-Location $PSScriptRoot
 function Check { if ($LASTEXITCODE -ne 0) { throw "Error de comando: $LASTEXITCODE" } }
 function Secret { $b = New-Object byte[] 24; $r = [Security.Cryptography.RandomNumberGenerator]::Create(); $r.GetBytes($b); $r.Dispose(); [BitConverter]::ToString($b).Replace('-','').ToLowerInvariant() }
 docker info --format '{{.ServerVersion}}'; Check
 docker exec banco_core_central pg_isready -U sibad_admin -d sibad_core; Check
 docker network inspect sibad_core_local_sibad_network --format '{{.Name}}'; Check
 if (-not (Test-Path .env)) {
   $old = Join-Path (Split-Path $PSScriptRoot -Parent) 'SIBAD-CORE-v1.1\.env'
   if (-not (Test-Path $old)) { throw 'No se encontro .env de V1.1. Extraiga V1.2 junto a V1.1.' }
   Copy-Item -LiteralPath $old -Destination .env
 }
 if (-not (Test-Path .env)) {
   $p=8081; while (Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue) { $p++ }
   @("APP_DB_PASSWORD=$(Secret)", "WEB_PASSWORD=$(Secret)", "WEB_PORT=$p") | Set-Content -Encoding ascii .env
 }
 $dbpass = ((Get-Content .env | Where-Object { $_ -like 'APP_DB_PASSWORD=*' }) -split '=',2)[1]
 if ($dbpass -notmatch '^[a-f0-9]{48}$') { throw 'APP_DB_PASSWORD invalida' }
 Get-Content -Raw permisos.sql | docker exec -i banco_core_central psql -X -v ON_ERROR_STOP=1 -v "app_password=$dbpass" -U sibad_admin -d sibad_core; Check
 docker compose -f compose.yml config --quiet; Check
 docker compose -f compose.yml up -d --build; Check
 $p = ((Get-Content .env | Where-Object { $_ -like 'WEB_PORT=*' }) -split '=',2)[1]
 $ok=$false
 for ($i=0;$i -lt 30;$i++) { try { $s=Invoke-RestMethod "http://127.0.0.1:$p/health"; if ($s.status -eq 'ok') { $ok=$true; break } } catch { Start-Sleep -Seconds 2 } }
 if (-not $ok) { docker compose -f compose.yml logs --tail=50; throw 'API no disponible' }
 Write-Host "Panel: http://127.0.0.1:$p (usuario operador; WEB_PASSWORD en .env)" -ForegroundColor Green
 Start-Process "http://127.0.0.1:$p"
