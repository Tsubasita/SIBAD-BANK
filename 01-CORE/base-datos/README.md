# SIBAD-CORE — fase 01

Extraer este ZIP en una carpeta propia dentro de Documentos/SIBAD-Grupo-05 (no sobrescribir archivos existentes). Abrir Docker Desktop y PowerShell en esa carpeta. Ejecutar:

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\instalar.ps1

La excepción de política solo afecta al proceso iniciado. El instalador genera una clave aleatoria en .env, conserva el archivo si existe, y no borra volúmenes. Si ya existe un contenedor llamado banco_core_central de otro proyecto, detenerse y revisar antes de modificarlo.

## pgAdmin instalado en Windows
Registrar servidor SIBAD CORE; host 127.0.0.1; puerto DB_PORT de .env (por defecto 5432); base sibad_core; usuario sibad_admin; clave DB_PASSWORD de .env. No compartir ese archivo.

Consulta de verificación:

    SELECT * FROM core.v_cuentas; SELECT SUM(saldo_real) FROM core.cuentas;

Total inicial esperado: USD 4600.00; siete tablas. Datos ficticios.

## Alcance
PostgreSQL 17, esquema y datos iniciales, parámetros 2PC y replicación preparados. No incluye todavía TLS, FDW remoto configurado, coordinador 2PC ni aplicación. Los nodos en equipos distintos no comparten una red bridge; sus puertos están limitados a localhost hasta configurar conectividad segura. No ejecutar docker compose down -v. Los SQL de inicialización solo se ejecutan en volúmenes nuevos.

Diagnóstico: docker compose ps; docker compose logs --tail=100. Si hay error, compartir salida sin contraseñas.
