-- Referencia CORE. Requiere tablas remotas importadas con postgres_fdw y mapeos TLS previamente configurados.
CREATE SCHEMA IF NOT EXISTS integrado;
CREATE OR REPLACE VIEW integrado.v_cuentas_reconstruidas AS
SELECT m.numero_cuenta,m.cedula,m.tipo_cuenta,c.saldo_real FROM remoto_movil.cuentas_fragmento m JOIN core.cuentas c USING(numero_cuenta);
CREATE OR REPLACE VIEW integrado.v_efectivo_atm AS SELECT cajero_id,SUM(denominacion*cantidad) AS efectivo_total FROM remoto_atm.inventario_efectivo GROUP BY cajero_id;
CREATE OR REPLACE VIEW integrado.v_conciliacion_atm AS
SELECT COALESCE(c.operacion_id,a.operacion_id) AS operacion_id,a.cajero_id,c.numero_cuenta AS cuenta_core,a.numero_cuenta AS cuenta_atm,c.monto AS monto_core,a.monto AS monto_atm,COALESCE(c.monto,0)-COALESCE(a.monto,0) AS diferencia,CASE WHEN c.operacion_id IS NULL THEN 'FALTA EN CORE' WHEN a.operacion_id IS NULL THEN 'FALTA EN ATM' WHEN c.numero_cuenta<>a.numero_cuenta THEN 'CUENTA NO COINCIDE' WHEN c.monto<>a.monto THEN 'DIFERENCIA DE MONTO' ELSE 'CONCILIADO' END AS resultado
FROM (SELECT * FROM core.movimientos WHERE canal='ATM' AND tipo='RETIRO') c FULL JOIN (SELECT * FROM remoto_atm.transacciones WHERE tipo='RETIRO' AND estado='APROBADA') a USING(operacion_id);
CREATE OR REPLACE VIEW integrado.v_discrepancias_atm AS SELECT * FROM integrado.v_conciliacion_atm WHERE resultado<>'CONCILIADO';
CREATE OR REPLACE VIEW integrado.v_resumen_conciliacion AS SELECT resultado,count(*) AS operaciones,sum(COALESCE(monto_core,0)) AS total_core,sum(COALESCE(monto_atm,0)) AS total_atm,sum(diferencia) AS diferencia_neta,sum(abs(diferencia)) AS diferencia_absoluta FROM integrado.v_conciliacion_atm GROUP BY resultado;
GRANT USAGE ON SCHEMA integrado TO sibad_core_app;
GRANT SELECT ON integrado.v_conciliacion_atm,integrado.v_discrepancias_atm,integrado.v_resumen_conciliacion TO sibad_core_app;
