\set ON_ERROR_STOP on
\echo === RECONSTRUCCION VERTICAL ===
SELECT * FROM cuentas_reconstruidas ORDER BY numero_cuenta;
SELECT sum(saldo_real) AS total_core FROM cuentas_reconstruidas;
SELECT count(*) AS claves_sin_pareja FROM cuentas_b b FULL JOIN remoto_movil.cuentas_a a USING(numero_cuenta) WHERE b.numero_cuenta IS NULL OR a.numero_cuenta IS NULL;
\echo === CONCILIACION ===
SELECT * FROM conciliacion ORDER BY cajero_id;
SELECT * FROM discrepancias ORDER BY operacion_id;
\echo === PREDICATE PUSHDOWN ===
EXPLAIN (ANALYZE,VERBOSE,COSTS OFF) SELECT operacion_id,monto FROM remoto_atm.retiros WHERE cajero_id='ATM-003';
\echo === AGREGACION REMOTA ===
EXPLAIN (ANALYZE,VERBOSE,COSTS OFF) SELECT sum(monto) FROM remoto_atm.retiros WHERE cajero_id='ATM-003';
SELECT sum(monto) AS total_atm_003 FROM remoto_atm.retiros WHERE cajero_id='ATM-003';
\echo === VISTA AGREGADA EN EL NODO ATM ===
SELECT * FROM remoto_atm.resumen_atm ORDER BY cajero_id;
DO $$ BEGIN
IF (SELECT count(*) FROM cuentas_reconstruidas)<>4 OR (SELECT sum(saldo_real) FROM cuentas_reconstruidas)<>4600 THEN RAISE EXCEPTION 'Reconstruccion incorrecta'; END IF;
IF EXISTS(SELECT 1 FROM cuentas_b b FULL JOIN remoto_movil.cuentas_a a USING(numero_cuenta) WHERE b.numero_cuenta IS NULL OR a.numero_cuenta IS NULL) THEN RAISE EXCEPTION 'Fragmentos incompletos'; END IF;
IF (SELECT sum(diferencia) FROM conciliacion)<>20 OR (SELECT count(*) FROM discrepancias)<>2 THEN RAISE EXCEPTION 'Conciliacion incorrecta'; END IF;
END $$;
\echo CONTROLES SQL OK
