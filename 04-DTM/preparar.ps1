param([Parameter(Mandatory=$true)][ValidateSet('core','atm','movil')][string]$Nodo)
$ErrorActionPreference='Stop'
function Check { if($LASTEXITCODE -ne 0){throw 'Comando Docker fallo; detener y revisar'} }
$map=@{core=@('banco_core_central','sibad_core');atm=@('banco_red_atm','sibad_atm');movil=@('banco_app_movil','sibad_movil')}
$c=$map[$Nodo][0]; $db=$map[$Nodo][1]
docker cp (Join-Path $PSScriptRoot "$Nodo.sql") "${c}:/tmp/sibad-dtm.sql"; Check
docker exec -it $c psql -X -v ON_ERROR_STOP=1 -U sibad_admin -d $db -f /tmp/sibad-dtm.sql; Check
$hba=(docker exec $c psql -X -U sibad_admin -d $db -Atc 'SHOW hba_file;').Trim(); Check
$tmp=Join-Path $env:TEMP ("sibad-dtm-"+[guid]::NewGuid()+'.conf')
docker cp "${c}:$hba" $tmp; Check
$original=[IO.File]::ReadAllText($tmp)
$rules="# SIBAD DTM TLS`nhostssl $db sibad_dtm all scram-sha-256`nhost all sibad_dtm all reject`n"
if(-not $original.Contains('# SIBAD DTM TLS')){
  $backup="$hba.dtm-"+(Get-Date -Format yyyyMMddHHmmss)
  docker exec -u root $c cp $hba $backup; Check
  [IO.File]::WriteAllText($tmp,$rules+$original,[Text.UTF8Encoding]::new($false))
  docker cp $tmp "${c}:/tmp/sibad-dtm-hba.conf"; Check
  docker exec -u root $c cp /tmp/sibad-dtm-hba.conf $hba; Check
  docker exec -u root $c chown postgres:postgres $hba; Check
  docker exec -u root $c chmod 600 $hba; Check
  $errors=(docker exec $c psql -X -U sibad_admin -d $db -Atc 'SELECT count(*) FROM pg_hba_file_rules WHERE error IS NOT NULL;').Trim(); Check
  if($errors -ne '0'){docker exec -u root $c cp $backup $hba; throw 'HBA invalido; restaurado'}
  docker exec $c psql -X -v ON_ERROR_STOP=1 -U sibad_admin -d $db -c 'SELECT pg_reload_conf();'; Check
}
Remove-Item $tmp -ErrorAction SilentlyContinue
Write-Host "Preparacion $Nodo terminada. Conserve la clave DTM de este nodo."
