# SIBAD BANK — Guia Sustentacion

Edición pública textual del documento académico. Figuras originales omitidas; consultar evidencias seleccionadas.

SIBAD BANK V2.0

Sistema Bancario de Administración Distribuida

## Guía práctica de sustentación

Universidad Laica Eloy Alfaro de Manabí
Facultad de Ciencias de la Vida y Tecnologías · Ingeniería de Software
Administración de Bases de Datos Distribuidas – 4B
Docente: Ing. Carlos Manosalvas G., Mg.
Grupo 5 · Alexander, Pablín y Axel
8 de diciembre de 2026

## Objetivo de esta guía

Exponer directamente desde las tres aplicaciones y las consolas PostgreSQL, sin diapositivas. Utilizar datos ficticios y evidencias guardadas. El tiempo propuesto es de 20 minutos, ajustable a la indicación del docente.

| Responsable | Tema | Tiempo |
| --- | --- | --- |
| Alexander | Arquitectura, CORE, FDW y DTM | 7 min |
| Pablín | ATM, retiro y conciliación | 5 min |
| Axel | MÓVIL, réplica y transferencia | 5 min |
| Equipo | F1–F4, cierre y preguntas | 3 min |

## Estado de entrega

Versión funcional estable según las confirmaciones del equipo. F1–F4 se trabajaron; F2 se demostró mediante un laboratorio manual separado. No se certifica cumplimiento perfecto de toda la rúbrica. El informe técnico de diseño y el repositorio DDL/DML son entregables adicionales que esta guía no sustituye. No actualizar la versión estable antes de exponer.

01  Preparación antes de exponer

Conectar Hamachi primero, confirmar las IP y abrir Docker Desktop. Iniciar únicamente los contenedores que estén detenidos. Mantener la VPN activa durante la exposición.

| Nodo | IP / PostgreSQL | Web local |
| --- | --- | --- |
| CORE | 192.0.2.10:5433 | 8081 |
| ATM | 192.0.2.20:5433 | 8082 |
| MÓVIL | 192.0.2.30:5434 | 8083 |

## Alexander — PowerShell

docker start banco_core_central
docker start sibad_core_web-web-1
docker start sibad_dtm_api

## Pablín — PowerShell

docker start banco_red_atm
docker start sibad_atm_web-web-1

## Axel — PowerShell

docker start banco_app_movil
docker start sibad_movil_web-web-1

## Comprobaciones comunes

docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

Verificar siete contenedores, tres PostgreSQL saludables y las tres páginas /distribuido en localhost (puertos 8081, 8082 y 8083). Pulsar Comprobar API DTM. En CORE, abrir Monitor DTM y Conciliación; confirmar que no haya decisiones pendientes ni discrepancias. No mostrar tokens ni contraseñas.

02  Alexander: arquitectura y CORE

## Guion oral

Buenas tardes, ingeniero y compañeros. Somos el Grupo 5 y presentamos SIBAD BANK, un prototipo académico para una cooperativa de ahorro y crédito. Nuestro problema es garantizar que diferentes canales bancarios no consuman dos veces los mismos fondos y que los movimientos distribuidos permanezcan consistentes. Implementamos tres servidores PostgreSQL 17 independientes, desplegados en Docker sobre tres laptops. Cada host tiene su red bridge local y Hamachi conecta los hosts. CORE administra las cuentas y el saldo autorizado; ATM controla efectivo; MÓVIL mantiene un fragmento de cuentas y solicitudes. Python y FastAPI integran los canales con un coordinador DTM que utiliza 2PC y decisiones persistentes. TLS protege las conexiones remotas.

## Demostración

docker exec -it banco_core_central psql -U sibad_admin -d sibad_core

\pset pager off
SELECT * FROM integrado.v_cuentas_reconstruidas;
SELECT slot_name, active FROM pg_replication_slots;
SELECT * FROM integrado.v_resumen_conciliacion;
SELECT * FROM integrado.v_discrepancias_atm;

Explicar que la vista reconstruye información mediante FDW sin que el usuario especifique IP. La ranura slot_sibad_movil activa evidencia la conexión de replicación. La conciliación debe mostrar importes coincidentes y cero discrepancias. Mostrar el Monitor DTM y el estado de la API en http://localhost:8081/distribuido.

## Mapa de responsabilidades

| Componente | Responsabilidad |
| --- | --- |
| CORE + API 8090 | Saldo, PIN hash, coordinación y decisiones |
| ATM | Cajeros, inventario, retiros |
| MÓVIL | Fragmento replicado y solicitudes |
| FDW / TLS | Consultas remotas y cifrado |
| DTM | Preparación, decisión global y recuperación |

03  Pablín: retiro y conciliación

## Guion oral

El nodo ATM administra los cajeros y su inventario de billetes. Cuando se solicita un retiro, CORE valida el PIN y el saldo, mientras ATM verifica la disponibilidad de efectivo. Los dos servidores preparan sus cambios y el DTM registra una decisión global. Así, el retiro y el movimiento financiero se coordinan mediante 2PC. La conciliación compara identificador, cuenta y monto de ambas bases.

## Prueba en vivo

Abrir http://localhost:8082/distribuido. Consultar una cuenta ficticia con fondos suficientes y PIN conocido. No usar la cuenta 1000000001 sin consultar su saldo: quedó en cero tras F13-01. Se sugiere 1000000002 si tiene fondos y PIN válido. Verificar ATM-001 e inventario. Generar un UUID con Nueva operación. Ejecutar un retiro de $10 y guardar comprobante JSON; consultar estado por el mismo UUID.

| Campo | Valor de demostración |
| --- | --- |
| Cuenta | 1000000002, si está disponible |
| PIN | PIN de prueba vigente, no proyectarlo |
| Cajero | ATM-001 |
| Monto | 10.00 |
| UUID | Nuevo; conservar para reintentos |

## Verificación en ATM

docker exec -it banco_red_atm psql -U sibad_admin -d sibad_atm

SELECT * FROM atm.v_efectivo_disponible;
SELECT * FROM pg_prepared_xacts;

Resultado esperado: retiro COMMIT finalizada true; inventario y saldo disminuyen $10; cero transacciones preparadas al terminar. Alexander pulsa Conciliación. Evidencia histórica confirmada: cinco retiros de $10, total CORE $50 y ATM $50, diferencia $0. No afirmar que estos totales son los actuales.

04  Axel: banca móvil y fragmentación

## Guion oral

MÓVIL proporciona el canal digital. Conserva una proyección de número de cuenta, cédula y tipo de cuenta, sincronizada mediante replicación lógica de PostgreSQL. El saldo financiero autorizado y el hash del PIN se mantienen en CORE. El fragmento se reconstruye por la clave número de cuenta usando INNER JOIN y FDW. En la transferencia normal ambos movimientos monetarios se ejecutan en CORE y se registra la solicitud en MÓVIL; la prueba de débito y crédito físicamente separados se realizó en un laboratorio independiente.

## Demostración de datos

docker exec -it banco_app_movil psql -U sibad_admin -d sibad_movil

SELECT * FROM movil.cuentas_fragmento;
SELECT subname, pid, received_lsn
FROM pg_stat_subscription;
SELECT * FROM pg_prepared_xacts;

Mostrar sub_sibad_cuentas activa y comparar números de cuenta con la vista de CORE. No mostrar hashes de PIN ni datos personales reales. La proyección está también en CORE por diseño de la réplica; no es una fragmentación física estrictamente disjunta.

## Transferencia desde la aplicación

Abrir http://localhost:8083/distribuido. Consultar una cuenta de origen con fondos suficientes; elegir otra cuenta como destino. Por ejemplo, origen 1000000002 y destino 1000000003 si ambos existen y están activos. Ingresar $10, PIN de prueba y UUID nuevo. Ejecutar; comprobar estado y guardar JSON. Alexander verifica el monitor y los saldos de ambas cuentas.

SELECT numero_cuenta, saldo_real FROM core.cuentas
WHERE numero_cuenta IN ('1000000002','1000000003');

Resultado esperado: origen disminuye $10, destino aumenta $10 y el total de ambos permanece constante. Esta transferencia no debe sumarse a la conciliación de retiros ATM.

05  F1: concurrencia y doble gasto

Requisito de la guía: comparar Read Committed con Serializable o bloqueo exclusivo; demostrar que una operación obtiene el bloqueo y la otra espera y reevalúa el saldo. El caso de negocio es un saldo de $100 con dos solicitudes simultáneas de $100.

## Demostración A — laboratorio CORE

En http://localhost:8081, buscar el laboratorio de concurrencia. Ejecutar los modos y guardar las evidencias. No usar cuentas financieras reales para el modo inseguro.

| Modo | Qué explicar |
| --- | --- |
| Read Committed sin bloqueo | Lectura obsoleta y pérdida de actualización en el escenario diseñado. |
| Read Committed con FOR UPDATE | Bloqueo de fila; el segundo acceso reevalúa saldo. |
| Serializable | Puede abortar una transacción por conflicto de serialización. |
| Interbloqueo | PostgreSQL detecta el ciclo y aborta una transacción víctima. |

## Demostración B — dos canales

Preparar una cuenta ficticia con exactamente $100 mediante depósito trazable en CORE. Confirmar efectivo en ATM-001 y una cuenta destino activa. Pablín prepara retiro $100 y Axel transferencia $100 desde la misma cuenta, con UUID diferentes. Ejecutar a la vez. No repetir si el estado es incierto; consultar el UUID primero.

Resultado reportado F13-01: 12/12 controles; una sola operación confirmó, la segunda fue rechazada o revertida, saldo final $0 y conciliación sin discrepancias. El DTM usa FOR UPDATE y un advisory lock global no bloqueante: puede responder «Otro coordinador activo». En tal caso, tras finalizar la primera operación y consultar el estado, el mismo UUID no procesado puede reintentarse. No afirmar que la segunda petición web necesariamente esperó en un bloqueo de fila; esa comparación corresponde al laboratorio.

06  F2: atomicidad entre nodos

Requisito: débito en MÓVIL y crédito en CORE, 2PC y prueba de corte de red. Se ejecutó en laboratorio_f13, separado de las cuentas bancarias normales. Evidencia reportada: 16/16 controles.

| Escenario | MÓVIL | CORE | Capital |
| --- | --- | --- | --- |
| Inicial | $500 | $300 | $800 |
| COMMIT de $100 | $400 | $400 | $800 |
| Segundo intento con ROLLBACK | $400 | $400 | $800 |

## Mostrar la evidencia existente (solo lectura)

Alexander, en CORE:

SELECT * FROM laboratorio_f13.cuentas;
SELECT * FROM laboratorio_f13.decisiones ORDER BY fecha;
SELECT gid, prepared FROM pg_prepared_xacts;

Axel, en MÓVIL:

SELECT * FROM laboratorio_f13.cuentas;
SELECT gid, prepared FROM pg_prepared_xacts;

## Explicar los comandos que se utilizaron

-- MÓVIL: dentro de BEGIN, débito de prueba
UPDATE laboratorio_f13.cuentas SET saldo=saldo-100
WHERE cuenta='ORIGEN-001' AND saldo>=100;
PREPARE TRANSACTION 'F13-02A-MOVIL';
-- CORE: dentro de BEGIN, crédito de prueba
UPDATE laboratorio_f13.cuentas SET saldo=saldo+100
WHERE cuenta='DESTINO-001';
PREPARE TRANSACTION 'F13-02A-CORE';

Después de preparar ambos nodos se registró COMMIT en CORE y se ejecutó COMMIT PREPARED en cada nodo. En el segundo intento se desconectó Hamachi antes de decidir COMMIT, se registró ROLLBACK y se revirtieron ambos preparados al recuperar la conexión. No repetir estos comandos históricos: los identificadores ya fueron utilizados. No desconectar Hamachi en la exposición. La coordinación fue manual, no automática por la API; esto debe declararse ante el docente.

07  F3 y F4: seguridad y optimización

## F3 — Fragmentación y reconstrucción

SELECT * FROM integrado.v_cuentas_reconstruidas;
SELECT pg_get_viewdef(
 'integrado.v_cuentas_reconstruidas'::regclass, true);
SELECT numero_cuenta, cedula, tipo_cuenta
FROM remoto_movil.cuentas_fragmento;

Explicar clave común, INNER JOIN y separación de atributos. Mostrar que el fragmento remoto no contiene saldo ni PIN hash. La vista no expone el hash. TLS verify-full verifica certificado y nombre/IP del servidor; las conexiones reportadas usaron TLS 1.3. Los roles sibad_link, sibad_repl, sibad_dtm y roles web tienen responsabilidades distintas. No mostrar secretos ni afirmar cumplimiento normativo bancario.

## F4 — Plan de ejecución

En CORE, comparar las filas sin agregar con el agregado remoto. Ejecutar EXPLAIN en ambas consultas; revisar Remote SQL y el número de filas efectivamente devueltas si se usa ANALYZE. No inventar mediciones de bytes o tiempos.

EXPLAIN (ANALYZE, VERBOSE)
SELECT denominacion, cantidad
FROM remoto_atm.inventario_efectivo;

EXPLAIN (ANALYZE, VERBOSE)
SELECT SUM(denominacion*cantidad) AS total
FROM remoto_atm.inventario_efectivo;

En el segundo plan buscar SUM en Remote SQL. Si aparece, ATM realiza la agregación y retorna un valor escalar. Si el plan decide agregar en CORE, reconocerlo y usar el plan de evidencia previo. Para demostrar empuje de predicado, añadir WHERE cajero_id = 'ATM-001' y revisar Remote SQL. El costo estimado no equivale a bytes transferidos.

## Conciliación

SELECT * FROM integrado.v_resumen_conciliacion;
SELECT * FROM integrado.v_discrepancias_atm;

08  Recuperación, contingencia y evidencias

## Recuperación real desde CORE

F13-03 fue confirmada por el equipo: se generó un fallo después de registrar COMMIT, se recuperó desde la web y se concilió. Para exponer, mostrar las capturas y el monitor; no generar fallos adicionales si el tiempo es corto.

Si el docente solicita la prueba en vivo y hay tiempo, suspender las demás operaciones, comprobar fondos de una cuenta ficticia y efectivo del cajero. Desde PowerShell de Alexander:

cd "C:\SIBAD-Grupo-05\SIBAD-DTM-V2"
Set-ExecutionPolicy -Scope Process Bypass -Force
$id = [guid]::NewGuid().ToString()
.\iniciar.ps1 retiro --id $id --origen 1000000002 `
  --cajero ATM-001 --monto 10 --fallo despues

Solo si se obtienen core PREPARED y atm PREPARED y el monitor muestra COMMIT sin finalizar: pulsar Recuperar pendientes en CORE, volver al monitor, comprobar finalizada true y conciliación. No usar ROLLBACK después de un COMMIT persistente. Si la recuperación web falla, usar el mismo UUID para seguimiento y recuperar por consola con .\iniciar.ps1 recuperar. No realizar otro retiro.

## Si falla la comunicación con MÓVIL

Test-NetConnection 192.0.2.30 -Port 5434

Comprobar Hamachi en ambos equipos y el contenedor MÓVIL. Si no hay operaciones pendientes, reiniciar ordenadamente Docker después de verificar Hamachi. No borrar volúmenes ni regenerar certificados. El incidente SSL anterior se resolvió tras apagar e iniciar los equipos; su causa exacta no se aisló. Si no se restablece, presentar evidencias previas y reconocer la indisponibilidad.

## Evidencias a tener abiertas

Capturas y JSON de F1, F2, DTM-04/05, idempotencia, conciliación y planes EXPLAIN; capturas de las tres interfaces y del monitor. Los resultados consignados se basan en la confirmación del equipo, no en una nueva ejecución independiente.

09  Preguntas del docente y cierre

## ¿Por qué es homogénea?

Los tres nodos usan PostgreSQL 17.

## ¿Por qué distribuida?

Hay almacenamiento y procesamiento en tres servidores físicos y operaciones coordinadas.

## ¿Qué es 2PC?

Preparación de cada participante y decisión global persistente. Luego confirmación o reversión.

## ¿Qué ocurre si se cae la red?

Se pierde temporalmente acceso remoto. Las transacciones preparadas pueden mantener bloqueos; al recuperar la comunicación se respeta la decisión global.

## ¿Qué es un UUID?

Identificador de operación. Reintentar con el mismo identificador evita duplicar efectos; un identificador nuevo representa una operación nueva.

## ¿FDW es lo mismo que replicación?

No. FDW consulta datos remotos; replicación mantiene una copia sincronizada.

## ¿Qué es pushdown?

Trasladar filtros y agregaciones compatibles al servidor remoto, reduciendo filas transferidas.

## ¿Qué limitaciones tiene SIBAD?

CORE es un punto único de coordinación; 2PC puede bloquear ante fallos. F2 inter-nodo es manual; la proyección replicada no es separación física estricta. Es un prototipo, no un banco de producción.

## Conclusión oral

SIBAD BANK permitió aplicar arquitectura distribuida, consultas remotas, replicación, concurrencia, seguridad y 2PC. Las pruebas confirmadas mostraron prevención del doble gasto, conservación del capital en el laboratorio y conciliación sin discrepancias. Reconocemos los límites del prototipo y la necesidad de fortalecer disponibilidad y automatización antes de cualquier uso productivo.

10  Matriz final de evaluación

| Rúbrica de la guía | Peso | Evidencia / situación |
| --- | --- | --- |
| Arquitectura | 5% | 3 nodos físicos, 7 contenedores, VPN y bridge local. |
| F1 | 15% | Laboratorio de aislamiento + F13-01 12/12. |
| F2 | 15% | F13-02 16/16; coordinación manual. Automatización inter-nodo estricta no implementada. |
| F3 | 15% | Proyección vertical replicada, INNER JOIN, TLS; no disjunción física estricta. |
| F4 | 15% | FDW y plan remoto reportados; presentar EXPLAIN. |
| Exposición | 30% | Guion y demostraciones de esta guía. |
| Informe | 5% | Informe técnico final y repositorio aún por consolidar. |

## Control final antes de ingresar al aula

☐ Hamachi conectado en los tres equipos.
☐ Siete contenedores activos.
☐ Tres interfaces y API DTM accesibles.
☐ Cuentas ficticias y efectivo suficientes.
☐ Monitor sin decisiones pendientes en los tres nodos.
☐ Conciliación sin discrepancias y réplica activa.
☐ Evidencias guardadas disponibles sin conexión.
☐ No compartir contraseñas, tokens ni claves privadas.

## Base documental

ULEAM, guía técnica de especificaciones y casos de aplicación, Administración de Bases de Datos Distribuidas – 4B, 2026 (2), Grupo 5, apartados 1–4. Archivo: Proyecto_Integrador_Bases_Datos_Distribuidas_8_Grupos.docx. Código revisado: paquetes SIBAD-CORE-FINAL y SIBAD-DTM-FINAL (dtm.py, index.html). Resultados: registros y confirmaciones del equipo en la conversación de desarrollo. Los comandos se destinan al entorno académico existente.