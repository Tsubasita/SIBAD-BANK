$ErrorActionPreference='Stop'
$root=Join-Path $env:LOCALAPPDATA 'SIBAD\web-v2-MOVIL'
$s=Get-Content "$root\rollback.json" -Raw | ConvertFrom-Json
foreach($f in $s.files){if(Test-Path "$($s.backup)\$f"){Copy-Item "$($s.backup)\$f" "$($s.ruta)\$f" -Force}else{if(Test-Path "$($s.ruta)\$f"){Remove-Item "$($s.ruta)\$f"}}}
if(Test-Path $s.override){Remove-Item $s.override}
$a=@('compose','-p',$s.project,'--project-directory',$s.ruta);foreach($f in $s.configs){$a+=@('-f',$f)};$a+=@('up','-d','--build','--no-deps',$s.service)
Push-Location $s.ruta;try{& docker @a;if($LASTEXITCODE -ne 0){throw 'Restauracion de imagen fallo'}}finally{Pop-Location}
