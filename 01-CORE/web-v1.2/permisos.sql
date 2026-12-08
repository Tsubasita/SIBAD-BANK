BEGIN;
 DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='sibad_core_app') THEN CREATE ROLE sibad_core_app LOGIN; END IF; END $$;
 ALTER ROLE sibad_core_app PASSWORD :'app_password';
 GRANT CONNECT ON DATABASE sibad_core TO sibad_core_app;
 GRANT USAGE ON SCHEMA core TO sibad_core_app;
 GRANT SELECT ON core.clientes, core.tipos_cuenta, core.cuentas, core.v_cuentas, core.movimientos, core.auditoria TO sibad_core_app;
GRANT INSERT ON core.clientes, core.cuentas, core.credenciales_bancarias, core.movimientos, core.auditoria TO sibad_core_app;
GRANT UPDATE (saldo_real) ON core.cuentas TO sibad_core_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA core TO sibad_core_app;
 COMMIT;

BEGIN;
CREATE SCHEMA IF NOT EXISTS laboratorio;
CREATE TABLE IF NOT EXISTS laboratorio.saldos (prueba UUID NOT NULL, cuenta INTEGER NOT NULL, saldo NUMERIC(16,2) NOT NULL CHECK(saldo>=0), PRIMARY KEY(prueba,cuenta));
GRANT USAGE ON SCHEMA laboratorio TO sibad_core_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON laboratorio.saldos TO sibad_core_app;
COMMIT;
