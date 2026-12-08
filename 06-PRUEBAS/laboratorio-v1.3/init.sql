CREATE TABLE saldo (id integer PRIMARY KEY CHECK(id=1), monto numeric(16,2) NOT NULL CHECK(monto>=0));
INSERT INTO saldo VALUES (1, 1000);
CREATE TABLE movimientos (operacion uuid PRIMARY KEY, cambio numeric(16,2) NOT NULL);
