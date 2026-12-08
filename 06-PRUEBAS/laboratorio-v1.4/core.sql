CREATE EXTENSION postgres_fdw;
CREATE TABLE cuentas_b(numero_cuenta text PRIMARY KEY,saldo_real numeric(16,2) NOT NULL CHECK(saldo_real>=0),pin_hash text NOT NULL);
INSERT INTO cuentas_b VALUES ('1000000001',100,'HASH_FICTICIO_1'),('1000000002',500,'HASH_FICTICIO_2'),('1000000003',1500,'HASH_FICTICIO_3'),('1000000004',2500,'HASH_FICTICIO_4');
CREATE TABLE movimientos(operacion_id text PRIMARY KEY,cajero_id text NOT NULL,monto numeric(16,2) NOT NULL CHECK(monto>0));
INSERT INTO movimientos VALUES ('LAB-1','ATM-001',100),('LAB-2','ATM-002',50),('LAB-3','ATM-003',20);
