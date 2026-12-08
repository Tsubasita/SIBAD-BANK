-- CORE: ejecutar por separado en pgAdmin
SELECT * FROM integrado.v_cuentas_reconstruidas;
SELECT * FROM integrado.v_resumen_conciliacion;
SELECT * FROM integrado.v_discrepancias_atm;
SELECT slot_name, active FROM pg_replication_slots;
SELECT id, datos->>'tipo' AS tipo, decision, finalizada FROM dtm_control.decisiones ORDER BY fecha DESC;
SELECT * FROM pg_prepared_xacts;
EXPLAIN (VERBOSE, COSTS) SELECT cajero_id, SUM(denominacion*cantidad) FROM remoto_atm.inventario_efectivo GROUP BY cajero_id;
-- Ejecutable en cada nodo
SELECT current_database(),current_user,ssl,version FROM pg_stat_ssl WHERE pid=pg_backend_pid();
