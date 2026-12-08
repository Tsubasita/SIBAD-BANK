\set ON_ERROR_STOP on
BEGIN;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='sibad_dtm') THEN CREATE ROLE sibad_dtm LOGIN; END IF; END $$;
ALTER ROLE sibad_dtm NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
CREATE SCHEMA IF NOT EXISTS dtm_control;
CREATE TABLE IF NOT EXISTS dtm_control.aplicadas(id uuid PRIMARY KEY);
ALTER TABLE movil.solicitudes DROP CONSTRAINT solicitudes_estado_check;
ALTER TABLE movil.solicitudes ADD CONSTRAINT solicitudes_estado_check CHECK(estado IN ('PENDIENTE_INTEGRACION','CANCELADA','CONFIRMADA'));
GRANT CONNECT ON DATABASE sibad_movil TO sibad_dtm;
GRANT USAGE ON SCHEMA dtm_control,movil TO sibad_dtm;
GRANT SELECT,INSERT ON dtm_control.aplicadas TO sibad_dtm;
GRANT SELECT ON movil.cuentas_fragmento TO sibad_dtm;
GRANT INSERT ON movil.solicitudes TO sibad_dtm;
COMMIT;
SET password_encryption='scram-sha-256';
\password sibad_dtm
