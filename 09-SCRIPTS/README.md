# Instalación y operación
1. Instalar Docker Desktop (contenedores Linux), PowerShell y Hamachi. Conectar VPN antes de Docker. Cada equipo instala su propio `base-datos` con `instalar.ps1`; revisar puerto local y configurar publicación limitada a IP VPN. CORE/ATM 5433, MÓVIL 5434. Nunca usar `down -v` sobre datos existentes.
2. Generar CA y certificados por nodo con SAN de su IP VPN, instalar en volumen PostgreSQL, activar SSL y reglas hostssl SCRAM. El laboratorio v1.5 muestra un ejemplo automatizado de TLS y replicación en una sola máquina. Crear roles de enlace limitados, mapeos FDW y réplica de la proyección de cuentas. La instalación física requiere adaptación manual; no se incluye el estado de configuración privada de las laptops.
3. Instalar web v1.1 y actualizar a v1.2 de cada módulo según README. Mantener `.env` local.
4. En cada nodo ejecutar `04-DTM/preparar.ps1 -Nodo core|atm|movil` con el valor correspondiente; establecer contraseñas privadas. En CORE construir `docker build -t sibad-dtm:v2 .` y ejecutar `iniciar.ps1 estado`.
5. Antes de compilar, sustituir IP de documentación por las IP VPN propias en `04-DTM/dtm.py`, `04-DTM/instalar-api.ps1` y los tres `web-final/integrado_web.py`. Revisar certificados. Ejecutar `instalar-api.ps1` como administrador en CORE. Distribuir únicamente el token correspondiente a cada canal.
6. Aplicar `web-final/actualizar.ps1` en cada equipo; requiere v1.2 original y verifica hashes. No ejecutar si ya está actualizado.
7. Verificar API y monitor en localhost:8081/distribuido, :8082/distribuido y :8083/distribuido.

## Arranque de instalación existente
Hamachi primero, después Docker Desktop. `docker start banco_core_central sibad_core_web-web-1 sibad_dtm_api` en CORE; `docker start banco_red_atm sibad_atm_web-web-1` en ATM; `docker start banco_app_movil sibad_movil_web-web-1` en MÓVIL. Revisar `docker ps`, monitor DTM, conciliación y réplica. Si hay pendientes no lanzar nuevas operaciones hasta resolverlas.
