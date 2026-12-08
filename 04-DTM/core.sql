\set ON_ERROR_STOP on
BEGIN;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='sibad_dtm') THEN CREATE ROLE sibad_dtm LOGIN; END IF; END $$;
ALTER ROLE sibad_dtm NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
CREATE SCHEMA IF NOT EXISTS dtm_control;
CREATE TABLE IF NOT EXISTS dtm_control.aplicadas (id uuid PRIMARY KEY);
CREATE TABLE IF NOT EXISTS dtm_control.decisiones (id uuid PRIMARY KEY, datos jsonb NOT NULL, decision text CHECK(decision IN ('COMMIT','ROLLBACK')), finalizada boolean NOT NULL DEFAULT false, fecha timestamptz DEFAULT now());
GRANT CONNECT ON DATABASE sibad_core TO sibad_dtm;
GRANT USAGE ON SCHEMA dtm_control,core TO sibad_dtm;
GRANT SELECT,INSERT ON dtm_control.aplicadas TO sibad_dtm;
GRANT SELECT,INSERT,UPDATE(decision,finalizada) ON dtm_control.decisiones TO sibad_dtm;
GRANT SELECT ON core.cuentas,core.movimientos TO sibad_dtm;
GRANT UPDATE(saldo_real) ON core.cuentas TO sibad_dtm;
GRANT INSERT ON core.movimientos TO sibad_dtm;
GRANT USAGE ON SEQUENCE core.movimientos_movimiento_id_seq TO sibad_dtm;
CREATE OR REPLACE FUNCTION dtm_control.pin_valido(cuenta text,pin text) RETURNS boolean LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$ SELECT COALESCE((SELECT pin_hash=public.crypt(pin,pin_hash) AND (bloqueado_hasta IS NULL OR bloqueado_hasta<=now()) FROM core.credenciales_bancarias WHERE numero_cuenta=cuenta),false) $$;
REVOKE ALL ON FUNCTION dtm_control.pin_valido(text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION dtm_control.pin_valido(text,text) TO sibad_dtm;
COMMIT;
SET password_encryption='scram-sha-256';
\password sibad_dtm
