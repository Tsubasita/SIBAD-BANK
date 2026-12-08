BEGIN;
 DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='sibad_atm_app') THEN CREATE ROLE sibad_atm_app LOGIN; END IF; END $$;
 ALTER ROLE sibad_atm_app PASSWORD :'app_password';
 GRANT CONNECT ON DATABASE sibad_atm TO sibad_atm_app;
 GRANT USAGE ON SCHEMA atm TO sibad_atm_app;
 GRANT SELECT ON atm.cajeros, atm.inventario_efectivo, atm.v_efectivo_disponible, atm.transacciones, atm.eventos TO sibad_atm_app;
GRANT UPDATE (estado) ON atm.cajeros TO sibad_atm_app;
GRANT INSERT ON atm.eventos TO sibad_atm_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA atm TO sibad_atm_app;
 COMMIT;

BEGIN;
GRANT UPDATE (cantidad) ON atm.inventario_efectivo TO sibad_atm_app;
COMMIT;
