BEGIN;
INSERT INTO core.tipos_cuenta(nombre,descripcion) VALUES ('AHORROS','Cuenta de ahorros'),('CORRIENTE','Cuenta corriente');
INSERT INTO core.clientes(cedula,nombres,apellidos,correo) VALUES ('TEST-001','Carlos','Demostracion','carlos@example.com'),('TEST-002','Maria','Demostracion','maria@example.com'),('TEST-003','Jose','Demostracion','jose@example.com'),('TEST-004','Ana','Demostracion','ana@example.com');
INSERT INTO core.cuentas(numero_cuenta,cliente_id,tipo_id,saldo_real) VALUES ('1000000001',1,1,100),('1000000002',2,1,500),('1000000003',3,2,1500),('1000000004',4,1,2500);
INSERT INTO core.credenciales_bancarias(numero_cuenta,pin_hash) VALUES ('1000000001',crypt('1234',gen_salt('bf',10))),('1000000002',crypt('2345',gen_salt('bf',10))),('1000000003',crypt('3456',gen_salt('bf',10))),('1000000004',crypt('4567',gen_salt('bf',10)));
INSERT INTO core.auditoria(usuario,accion,entidad) VALUES ('SISTEMA','INICIALIZACION','CORE');
COMMIT;
