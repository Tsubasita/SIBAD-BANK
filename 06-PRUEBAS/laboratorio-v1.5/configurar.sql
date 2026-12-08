\set ON_ERROR_STOP on
BEGIN;
CREATE SCHEMA IF NOT EXISTS remoto_atm;
CREATE SCHEMA IF NOT EXISTS remoto_movil;
CREATE SERVER IF NOT EXISTS atm_srv FOREIGN DATA WRAPPER postgres_fdw OPTIONS (host 'atm', dbname 'lab', port '5432', sslmode 'verify-full', sslrootcert '/ca/ca.crt');
CREATE SERVER IF NOT EXISTS movil_srv FOREIGN DATA WRAPPER postgres_fdw OPTIONS (host 'movil', dbname 'lab', port '5432', sslmode 'verify-full', sslrootcert '/ca/ca.crt');
DROP USER MAPPING IF EXISTS FOR CURRENT_USER SERVER atm_srv;
DROP USER MAPPING IF EXISTS FOR CURRENT_USER SERVER movil_srv;
CREATE USER MAPPING FOR CURRENT_USER SERVER atm_srv OPTIONS (user 'fdw_lector', password :'fdw_password');
CREATE USER MAPPING FOR CURRENT_USER SERVER movil_srv OPTIONS (user 'fdw_lector', password :'fdw_password');
CREATE FOREIGN TABLE IF NOT EXISTS remoto_atm.retiros(operacion_id text,cajero_id text,monto numeric(16,2)) SERVER atm_srv OPTIONS(schema_name 'public',table_name 'retiros');
CREATE FOREIGN TABLE IF NOT EXISTS remoto_atm.resumen_atm(cajero_id text,total numeric) SERVER atm_srv OPTIONS(schema_name 'public',table_name 'resumen_atm');
CREATE FOREIGN TABLE IF NOT EXISTS remoto_movil.cuentas_a(numero_cuenta text,cedula text,tipo_cuenta text) SERVER movil_srv OPTIONS(schema_name 'public',table_name 'cuentas_a');
CREATE OR REPLACE VIEW cuentas_reconstruidas AS SELECT a.numero_cuenta,a.cedula,a.tipo_cuenta,b.saldo_real FROM remoto_movil.cuentas_a a JOIN cuentas_b b USING(numero_cuenta);
CREATE OR REPLACE VIEW conciliacion AS SELECT coalesce(c.cajero_id,a.cajero_id) cajero_id,coalesce(c.total,0) total_core,coalesce(a.total,0) total_atm,coalesce(a.total,0)-coalesce(c.total,0) diferencia FROM (SELECT cajero_id,sum(monto) total FROM movimientos GROUP BY cajero_id)c FULL JOIN remoto_atm.resumen_atm a USING(cajero_id);
CREATE OR REPLACE VIEW discrepancias AS SELECT coalesce(c.operacion_id,a.operacion_id) operacion_id,c.monto monto_core,a.monto monto_atm,c.cajero_id cajero_core,a.cajero_id cajero_atm FROM movimientos c FULL JOIN remoto_atm.retiros a USING(operacion_id) WHERE c.operacion_id IS NULL OR a.operacion_id IS NULL OR c.monto IS DISTINCT FROM a.monto OR c.cajero_id IS DISTINCT FROM a.cajero_id;
COMMIT;
