CREATE EXTENSION IF NOT EXISTS postgres_fdw;
CREATE SCHEMA movil;
CREATE TABLE movil.cuentas_fragmento(numero_cuenta varchar(20) PRIMARY KEY, cedula varchar(20) NOT NULL, tipo_cuenta varchar(50) NOT NULL);
CREATE TABLE movil.solicitudes(operacion_id uuid PRIMARY KEY, origen varchar(20) NOT NULL REFERENCES movil.cuentas_fragmento, destino varchar(20) NOT NULL, monto numeric(16,2) NOT NULL CHECK(monto>0), estado text NOT NULL DEFAULT 'PENDIENTE_INTEGRACION' CHECK(estado IN ('PENDIENTE_INTEGRACION','CANCELADA')), fecha timestamptz NOT NULL DEFAULT now(), CHECK(origen<>destino));
