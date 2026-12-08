$ErrorActionPreference='Stop'
function Check { if($LASTEXITCODE -ne 0){throw 'Comando Docker/Windows fallo; revise la salida.'} }
function Plain($label){$s=Read-Host $label -AsSecureString; $b=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($s); try{[Runtime.InteropServices.Marshal]::PtrToStringBSTR($b)}finally{[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b)}}
$ip='192.0.2.10'
if(-not (Get-NetIPAddress -IPAddress $ip -ErrorAction SilentlyContinue)){throw 'Conecte Hamachi CORE primero.'}
if(docker ps -a --format '{{.Names}}' | Where-Object {$_ -eq 'sibad_dtm_api'}){throw 'API ya existe. No se reemplaza automaticamente.'}
$root=Join-Path $env:LOCALAPPDATA 'SIBAD\api-v2'
New-Item -ItemType Directory -Force $root | Out-Null
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
icacls $root /inheritance:r /grant:r "*${sid}:(OI)(CI)F" '*S-1-5-18:(OI)(CI)F' | Out-Null; Check
$cert=Join-Path $root 'cert'; New-Item -ItemType Directory -Force $cert | Out-Null
foreach($f in @('ca.crt','server.crt','server.key')){docker cp "banco_core_central:/var/lib/postgresql/data/tls/$f" "$cert\$f"; Check}
$rule='SIBAD DTM API VPN 8090'
if(-not (Get-NetFirewallRule -DisplayName $rule -ErrorAction SilentlyContinue)){
 New-NetFirewallRule -DisplayName $rule -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8090 -LocalAddress $ip -RemoteAddress @('192.0.2.10','192.0.2.20','192.0.2.30') -Profile Any | Out-Null
}
Push-Location $PSScriptRoot
try {
 docker build -f Dockerfile.api -t sibad-dtm-api:v2 .; Check
 foreach($n in @('CORE','ATM','MOVIL')){
   $tokenPath=Join-Path $root "token-$n.txt"
   if(!(Test-Path $tokenPath)){$bytes=New-Object byte[] 32; $rng=[Security.Cryptography.RandomNumberGenerator]::Create(); try{$rng.GetBytes($bytes)}finally{$rng.Dispose()}; [IO.File]::WriteAllText($tokenPath,([BitConverter]::ToString($bytes).Replace('-','').ToLower()),[Text.UTF8Encoding]::new($false))}
   [Environment]::SetEnvironmentVariable("DTM_TOKEN_$n",[IO.File]::ReadAllText($tokenPath),'Process')
   [Environment]::SetEnvironmentVariable("DTM_PW_$n",(Plain "Clave sibad_dtm $n"),'Process')
 }
 docker run -d --name sibad_dtm_api --network sibad_core_local_sibad_network --publish "${ip}:8090:8090" --mount "type=bind,source=$cert,target=/cert,readonly" --env DTM_PW_CORE --env DTM_PW_ATM --env DTM_PW_MOVIL --env DTM_TOKEN_CORE --env DTM_TOKEN_ATM --env DTM_TOKEN_MOVIL --restart unless-stopped sibad-dtm-api:v2; Check
 Start-Sleep -Seconds 3
 docker ps --filter 'name=sibad_dtm_api'; docker logs --tail 20 sibad_dtm_api
 Write-Host "Tokens privados en $root. Comparta solo token-ATM.txt con Pablin y token-MOVIL.txt con Axel por canal seguro. No comparta token-CORE ni cert/server.key."
}finally{
 foreach($n in @('CORE','ATM','MOVIL')){[Environment]::SetEnvironmentVariable("DTM_PW_$n",$null,'Process');[Environment]::SetEnvironmentVariable("DTM_TOKEN_$n",$null,'Process')}
 Pop-Location
}
