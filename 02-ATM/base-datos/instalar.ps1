$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Check-Native { if ($LASTEXITCODE -ne 0) { throw "Comando fallido (codigo $LASTEXITCODE). Revise el mensaje anterior." } }
try {
    docker info --format '{{.ServerVersion}}'; Check-Native
    docker compose version; Check-Native
    if (-not (Test-Path '.env')) {
        $bytes = New-Object byte[] 24
        $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
        $rng.GetBytes($bytes); $rng.Dispose()
        $password = [BitConverter]::ToString($bytes).Replace('-','').ToLowerInvariant()
        $port = 5433
        while (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) { $port++ }
        @("DB_PASSWORD=$password", "DB_PORT=$port") | Set-Content -Encoding ascii .env
    }
    docker compose config --quiet; Check-Native
    docker compose pull; Check-Native
    docker compose up -d --wait --wait-timeout 180; Check-Native
    docker compose ps; Check-Native
    docker compose exec -T atm psql -X -v ON_ERROR_STOP=1 -U sibad_admin -d sibad_atm -c "\dt atm.*"; Check-Native
    docker compose exec -T atm psql -X -v ON_ERROR_STOP=1 -U sibad_admin -d sibad_atm -c "SELECT * FROM atm.v_efectivo_disponible; SELECT SUM(efectivo_disponible) FROM atm.v_efectivo_disponible;"; Check-Native
    docker compose exec -T atm psql -X -v ON_ERROR_STOP=1 -U sibad_admin -d sibad_atm -c "SHOW max_prepared_transactions; SHOW wal_level;"; Check-Native
    Write-Host 'Instalacion y consultas completadas. Revise los resultados.' -ForegroundColor Green
    Write-Host 'pgAdmin: host 127.0.0.1, usuario sibad_admin, base sibad_atm. Consulte DB_PORT y DB_PASSWORD en .env (privado).'
} catch {
    Write-Host $_ -ForegroundColor Red
    docker compose logs --tail=60
    exit 1
}
