SIBAD BANK V2 - API DTM (solo CORE)

1. Hamachi conectado, Docker Desktop activo y banco_core_central healthy. Confirmar que el DTM por consola no tiene pendientes.
2. Extraer este ZIP en carpeta nueva. Abrir PowerShell COMO ADMINISTRADOR en ella.
3. Set-ExecutionPolicy -Scope Process Bypass -Force
4. .\instalar-api.ps1
5. Introducir claves existentes sibad_dtm de CORE, ATM y MOVIL. No se modifican las claves ni se ejecutan migraciones SQL.
6. Confirmar docker ps --filter name=sibad_dtm_api y docker logs --tail 30 sibad_dtm_api. API publicada solo en 192.0.2.10:8090.
7. Tokens en %LOCALAPPDATA%\SIBAD\api-v2. Entregar token-ATM.txt solo a Pablin y token-MOVIL.txt solo a Axel por un canal seguro. Conservar token-CORE.txt. No compartir server.key, claves ni archivo de inspeccion de contenedor.
8. Instalar paquetes web. El CLI original sigue disponible, comparte advisory lock con API. No ejecutar pruebas de fallo intencionales durante operacion normal.
9. Si se requiere detener API: docker stop sibad_dtm_api. Antes de apagar, verificar pendientes mediante monitor y recuperar si corresponde. Para reanudar: Hamachi primero, Docker, PostgreSQL y docker start sibad_dtm_api.

El servicio usa certificado CORE vigente y la misma CA. Reutiliza la clave TLS del host CORE dentro de su frontera local; en despliegue productivo se recomienda certificado propio, gestion de secretos y limitacion de intentos PIN. Las claves de DTM quedan en entorno de contenedor, visibles a administradores Docker.

Validacion local: sintaxis Python/JS y pruebas HTTP simuladas; no se ejecuto Docker, PowerShell ni PostgreSQL reales en el entorno de preparacion.
Transferencia: ambos movimientos contables siguen en CORE, con registro confirmado en MOVIL. No confundir con debito y credito en servidores distintos; ese requisito academico queda pendiente.
