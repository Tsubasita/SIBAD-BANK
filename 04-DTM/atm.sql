\set ON_ERROR_STOP on
BEGIN;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='sibad_dtm') THEN CREATE ROLE sibad_dtm LOGIN; END IF; END $$;
ALTER ROLE sibad_dtm NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
CREATE SCHEMA IF NOT EXISTS dtm_control;
CREATE TABLE IF NOT EXISTS dtm_control.aplicadas(id uuid PRIMARY KEY);
GRANT CONNECT ON DATABASE sibad_atm TO sibad_dtm;
GRANT USAGE ON SCHEMA dtm_control,atm TO sibad_dtm;
GRANT SELECT,INSERT ON dtm_control.aplicadas TO sibad_dtm;
GRANT SELECT ON atm.cajeros,atm.inventario_efectivo TO sibad_dtm;
GRANT UPDATE(cantidad) ON atm.inventario_efectivo TO sibad_dtm;
GRANT UPDATE(estado) ON atm.cajeros TO sibad_dtm;
GRANT INSERT ON atm.transacciones,atm.detalle_retiro TO sibad_dtm;
COMMIT;
SET password_encryption='scram-sha-256';
\password sibad_dtm
