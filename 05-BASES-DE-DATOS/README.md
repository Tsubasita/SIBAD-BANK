# SQL y configuración distribuida
Los DDL/DML originales están en `01-CORE/base-datos/database`, `02-ATM/base-datos/database` y `03-MOVIL/base-datos/database`. Los roles web se crean con `permisos.sql` de cada web v1.2. Los roles DTM se preparan con los tres SQL de `04-DTM`.

Los scripts `consultas.sql` son de lectura para la sustentación en CORE; la vista reconstruida y las vistas de conciliación dependen de la configuración FDW realizada en las laptops. `integracion-referencia.sql` reproduce las definiciones de referencia, no un volcado del servidor. Revisar antes de aplicar. Configurar TLS verify-full, certificados SAN y roles remotos por separado; no guardar contraseñas en Git.
