BEGIN;
 DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='sibad_movil_app') THEN CREATE ROLE sibad_movil_app LOGIN; END IF; END $$;
 ALTER ROLE sibad_movil_app PASSWORD :'app_password';
 GRANT CONNECT ON DATABASE sibad_movil TO sibad_movil_app;
 GRANT USAGE ON SCHEMA movil TO sibad_movil_app;
 GRANT SELECT ON movil.cuentas_fragmento, movil.solicitudes TO sibad_movil_app;
 GRANT INSERT ON movil.solicitudes TO sibad_movil_app;
GRANT UPDATE (estado) ON movil.solicitudes TO sibad_movil_app;
COMMIT;