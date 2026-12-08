CREATE TABLE retiros(operacion_id text PRIMARY KEY,cajero_id text NOT NULL,monto numeric(16,2) NOT NULL CHECK(monto>0));
INSERT INTO retiros VALUES ('LAB-1','ATM-001',100),('LAB-2','ATM-002',50),('LAB-3','ATM-003',30),('LAB-4','ATM-003',10);
CREATE VIEW resumen_atm AS SELECT cajero_id,sum(monto) AS total FROM retiros GROUP BY cajero_id;
CREATE ROLE fdw_lector LOGIN;
GRANT CONNECT ON DATABASE lab TO fdw_lector;
GRANT USAGE ON SCHEMA public TO fdw_lector;
GRANT SELECT ON retiros,resumen_atm TO fdw_lector;
