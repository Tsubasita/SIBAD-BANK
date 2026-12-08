$ErrorActionPreference='Stop'
$node='MOVIL'; $container='sibad_movil_web-web-1'
function Check { if($LASTEXITCODE -ne 0){throw 'Docker fallo; revise salida. Respaldo conservado.'} }
function Plain($label){$s=Read-Host $label -AsSecureString;$b=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($s);try{[Runtime.InteropServices.Marshal]::PtrToStringBSTR($b)}finally{[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b)}}
$info=(docker inspect $container | ConvertFrom-Json)[0]; Check
$labels=$info.Config.Labels; $ruta=$labels.'com.docker.compose.project.working_dir';$project=$labels.'com.docker.compose.project';$service=$labels.'com.docker.compose.service'
$configs=@($labels.'com.docker.compose.project.config_files' -split ',' | Where-Object {$_ -and (Split-Path $_ -Leaf) -ne 'compose.sibad-final.json'})
if(!$ruta -or !$project -or !$service -or !$configs.Count -or !(Test-Path $ruta)){throw 'No se pudo localizar Compose original.'}
foreach($f in $configs){if(!(Test-Path $f)){throw "No existe $f"}}
$hashes=Get-Content "$PSScriptRoot\original.sha256.json" -Raw | ConvertFrom-Json
foreach($h in $hashes.PSObject.Properties){$target=Join-Path $ruta $h.Name;if(!(Test-Path $target) -or (Get-FileHash $target -Algorithm SHA256).Hash.ToLower() -ne $h.Value){throw "Version local diferente: $target. No se sobrescribe. Envie el archivo actualizado."}}
$secretRoot=Join-Path $env:LOCALAPPDATA "SIBAD\web-v2-$node"
New-Item -ItemType Directory -Force $secretRoot | Out-Null
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
icacls $secretRoot /inheritance:r /grant:r "*${sid}:(OI)(CI)F" '*S-1-5-18:(OI)(CI)F' | Out-Null; Check
$ca=Join-Path $env:LOCALAPPDATA 'SIBAD\tls\ca.crt'
if(!(Test-Path $ca)){$ca=Join-Path $env:LOCALAPPDATA 'SIBAD\tls-vpn\ca.crt'}
if(!(Test-Path $ca)){throw 'No se encontro CA de SIBAD.'}
$token=Plain "Token privado $node (entregado por Alexander)"
if($token -notmatch '^[0-9a-f]{64}$'){throw 'Token invalido: se requieren 64 caracteres hexadecimales.'}
$envfile=Join-Path $secretRoot 'api.env';[IO.File]::WriteAllText($envfile,"SIBAD_DTM_TOKEN=$token`n",[Text.UTF8Encoding]::new($false));$token=$null
$backup=Join-Path $secretRoot ('backup-'+(Get-Date -Format yyyyMMdd-HHmmss));New-Item -ItemType Directory -Force $backup | Out-Null
$files=@('app.py','index.html','Dockerfile','requirements.txt','integrado_web.py','distribuido.html')
foreach($f in $files){if(Test-Path "$ruta\$f"){Copy-Item "$ruta\$f" $backup -Force}}
$override=Join-Path $ruta 'compose.sibad-final.json'
if(Test-Path $override){throw 'Override ya existente. No se sobrescribe.'}
$state=@{ruta=$ruta;project=$project;service=$service;configs=$configs;backup=$backup;files=$files;override=$override}
[IO.File]::WriteAllText((Join-Path $secretRoot 'rollback.json'),($state|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
$services=@{};$services[$service]=@{env_file=@($envfile.Replace('\','/'));volumes=@(@{type='bind';source=$ca.Replace('\','/');target='/sibad-ca/ca.crt';read_only=$true})}
[IO.File]::WriteAllText($override,(@{services=$services}|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
foreach($f in $files){Copy-Item "$PSScriptRoot\$f" "$ruta\$f" -Force}
$argsCompose=@('compose','-p',$project,'--project-directory',$ruta);foreach($f in $configs){$argsCompose+=@('-f',$f)};$argsCompose+=@('-f',$override,'up','-d','--build','--no-deps',$service)
Push-Location $ruta
try{& docker @argsCompose; Check; docker ps --filter "name=$container"; docker logs --tail 20 $container;Write-Host "Aplicacion actualizada. Respaldo: $backup"}finally{Pop-Location}
