BEGIN;
INSERT INTO atm.cajeros(cajero_id,ubicacion) VALUES ('ATM-001','Manta - Matriz'),('ATM-002','Portoviejo - Agencia'),('ATM-003','Pichincha - Agencia');
INSERT INTO atm.denominaciones VALUES (10),(20),(50),(100);
INSERT INTO atm.inventario_efectivo VALUES ('ATM-001',10,100),('ATM-001',20,100),('ATM-001',50,20),('ATM-001',100,10),('ATM-002',10,50),('ATM-002',20,50),('ATM-002',50,20),('ATM-002',100,5),('ATM-003',10,100),('ATM-003',20,50),('ATM-003',50,10),('ATM-003',100,5);
INSERT INTO atm.eventos(cajero_id,tipo,descripcion) SELECT cajero_id,'INICIALIZACION','Cajero habilitado para pruebas' FROM atm.cajeros;
COMMIT;
