# Matriz de pruebas
| Prueba | Procedimiento | Resultado informado |
|---|---|---|
| F1 | ATM y MÓVIL solicitan $100 de cuenta con $100 | Una confirmación, saldo 0; 12/12 controles |
| F2 | Laboratorio manual en dos servidores, saldo inicial 500/300; transferir 100 | 400/400, rollback posterior conserva $800; 16/16 |
| F3 | INNER JOIN por número de cuenta, FDW y réplica lógica | Reconstrucción correcta, TLS activo |
| F4 | EXPLAIN VERBOSE y Remote SQL en CORE | Pushdown reportado por el equipo |
| DTM | Saldo insuficiente, fallo antes y después de COMMIT, reintento, aislamiento, conciliación | 14/14 controles |
| Recuperación | CLI genera pendiente; CORE web recupera | Confirmado por equipo |

Los laboratorios versionados son entornos aislados; revisar sus README antes de iniciar. No ejecutar sobre producción. La prueba manual F2 se describe en la guía de sustentación.
