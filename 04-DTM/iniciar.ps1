param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Argumentos)
$ErrorActionPreference='Stop'
$ca=Join-Path $env:LOCALAPPDATA 'SIBAD\tls\ca.crt'
if(-not (Test-Path $ca)){throw "No se encontro CA: $ca"}
if(-not $Argumentos){$Argumentos=@('estado')}
docker run --rm -it --network sibad_core_local_sibad_network --mount "type=bind,source=$ca,target=/cert/ca.crt,readonly" sibad-dtm:v2 @Argumentos
