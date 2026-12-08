# SIBAD CORE V1.2
Extraer junto a SIBAD-CORE-v1.1, no dentro de esa carpeta. Con Docker Desktop activo ejecutar `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\actualizar.ps1` desde V1.2. Se copia localmente el .env anterior, se preserva puerto, usuario y contraseña y se actualiza el mismo proyecto Compose. No se reemplaza PostgreSQL ni se borran volúmenes.

CORE: ejecutar los cuatro modos de laboratorio y descargar JSON. Inseguro: 200 autorizados, saldo 0, diferencia -100; bloqueo: 100 autorizados, saldo 0; serializable: un 40001; deadlock: un 40P01. Verificar resultado_esperado_observado=true. Las pruebas usan tabla aislada y eliminan sus filas al terminar. Monitor limitado a sesiones del usuario de aplicación.
ATM: recarga local de inventario y resumen; no repetir recarga si respuesta incierta sin comprobar inventario. Retiros bloqueados hasta integración.

Rollback de aplicación: ejecutar actualizar.ps1 en carpeta V1.1; no elimina esquema adicional ni datos. No compartir .env. Aplicación solo localhost. No se ha probado Docker en entorno de generación. Conexión física, TLS y móvil pendientes.
