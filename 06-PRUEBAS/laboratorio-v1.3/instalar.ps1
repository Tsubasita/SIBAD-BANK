$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function DockerCheck { if ($LASTEXITCODE -ne 0) { throw 'Docker devolvio un error. Revise el mensaje anterior.' } }
docker info --format '{{.ServerVersion}}'
DockerCheck
if (!(Test-Path .env)) {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes); $rng.Dispose()
    $password = [BitConverter]::ToString($bytes).Replace('-','').ToLower()
    Set-Content -Encoding ASCII .env "LAB_PASSWORD=$password"
}
docker compose config --quiet
DockerCheck
docker compose up -d --wait core atm
DockerCheck
docker compose build dtm
DockerCheck
docker compose run --rm --no-deps dtm status
DockerCheck
