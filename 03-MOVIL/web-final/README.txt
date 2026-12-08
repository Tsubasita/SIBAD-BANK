SIBAD BANK V2 - MOVIL

1. Mantener Hamachi y Docker Desktop activos. No detener PostgreSQL.
2. CORE debe haber instalado primero SIBAD-DTM-FINAL y entregado el token privado de este canal.
3. Extraer este ZIP fuera de la carpeta original. Abrir PowerShell en esta carpeta.
4. Set-ExecutionPolicy -Scope Process Bypass -Force
5. .\actualizar.ps1
   Introducir el token de 64 caracteres (no la clave PostgreSQL). El script identifica la carpeta original por etiquetas Docker, verifica hashes, guarda respaldo y reconstruye solo la web.
6. Abrir http://localhost:8083/distribuido e iniciar sesion con operador y la clave web habitual. Comprobar API DTM.
7. Si falla la reconstruccion, revisar salida; si existe rollback.json en LOCALAPPDATA/SIBAD/web-v2-MOVIL, se puede ejecutar .\restaurar.ps1 desde esta carpeta. No borra datos de PostgreSQL.

Los tokens quedan fuera del proyecto, con ACL local, y dentro del entorno del contenedor (accesible a administradores Docker). No compartir .env ni docker inspect completo.
Mantener las operaciones antiguas en historial: no procesar automaticamente solicitudes pendientes antiguas.
Pruebas reales pendientes: HTTPS y red Hamachi, retiro, transferencia, concurrencia entre canales, recuperacion y conciliacion.
