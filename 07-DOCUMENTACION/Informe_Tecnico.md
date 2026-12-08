# SIBAD BANK — Informe Tecnico

Edición pública textual del documento académico. Figuras originales omitidas; consultar evidencias seleccionadas.

UNIVERSIDAD LAICA ELOY ALFARO DE MANABÍ

Facultad de Ciencias de la Vida y Tecnologías

Carrera de Ingeniería de Software

SIBAD BANK V2.0

Sistema Bancario de Administración Distribuida

INFORME TÉCNICO DEL PROYECTO INTEGRADOR

Banca móvil y conciliación de cajeros automáticos (ATM)

| Información académica | Detalle |
| --- | --- |
| Asignatura | Administración de Bases de Datos Distribuidas – 4B |
| Grupo | 5 |
| Integrantes | Alexander · Pablín · Axel |
| Docente | Ing. Carlos Manosalvas G., Mg. |
| Periodo | 2026 (2) |
| Fecha | 8 de diciembre de 2026 |

Prototipo académico con datos ficticios. No constituye un sistema bancario de producción.

## 1. Resumen ejecutivo y alcance

SIBAD BANK V2.0 integra tres instancias PostgreSQL 17 desplegadas en contenedores Docker sobre tres computadoras independientes. El nodo CORE administra cuentas y decisiones globales; ATM gestiona efectivo y retiros; MÓVIL conserva una proyección de cuentas y registra transferencias. Una VPN Hamachi conecta los equipos y TLS protege las comunicaciones. Python, psycopg y FastAPI implementan el coordinador y las interfaces web.

El proyecto abordó la pérdida de actualización y el doble gasto, la atomicidad entre participantes, la separación de atributos sensibles y la optimización de consultas remotas. El equipo confirmó pruebas de concurrencia, recuperación, replicación y conciliación; en una captura de conciliación se observan cinco retiros por USD 50 en ambos nodos y ninguna diferencia.

## Objetivo general

Implementar y validar un prototipo bancario distribuido homogéneo que garantice consistencia transaccional y acceso seguro a información de distintos nodos.

## Objetivos específicos

1. Desplegar tres nodos independientes con Docker y enlaces remotos.
2. Implementar proyección vertical, reconstrucción y replicación lógica.
3. Coordinar operaciones mediante 2PC, aislamiento, bloqueos e idempotencia.
4. Verificar conciliación, optimización, seguridad y recuperación ante fallos.

## Alcance y fuentes de evidencia

Se utilizaron la guía técnica docente, los paquetes de código y las capturas reales compartidas durante el desarrollo. Los resultados de pruebas sin captura adjunta se identifican como confirmaciones del equipo; no se presentan como nuevas ejecuciones independientes. Los diagramas son elaboración propia, no capturas del entorno.

## Organización del informe

2. Arquitectura y despliegue · 3. Modelo de datos · 4. Fragmentación y replicación · 5. Coordinación 2PC · 6. Interfaces · 7. Pruebas F1–F4 · 8. Seguridad · 9. Incidencias · 10. Operación y entregables · 11. Conclusiones y referencias.

## 2. Arquitectura y despliegue

Figura 1. Topología lógica y física. Elaboración propia a partir de la configuración confirmada.

Cada equipo dispone de una red Docker bridge local y un volumen persistente independiente. Hamachi enlaza los hosts; los puertos publicados dirigen conexiones hacia el puerto interno 5432. No se trata de una única red bridge extendida entre computadoras.

| Nodo / base | Contenedor PostgreSQL | Proyecto Compose |
| --- | --- | --- |
| CORE / sibad_core | banco_core_central | sibad_core_local |
| ATM / sibad_atm | banco_red_atm | sibad_atm_local |
| MÓVIL / sibad_movil | banco_app_movil | sibad_movil_local |

La API DTM reside en CORE (8090 HTTPS). Las interfaces web se publican en loopback 8081, 8082 y 8083. Se confirmaron siete contenedores: tres bases, tres aplicaciones y una API. La imagen PostgreSQL utiliza max_prepared_transactions=100; CORE habilita wal_level=logical. Los volúmenes persisten datos al reiniciar contenedores.

## 3. Modelo de datos y restricciones

Figura 2. Modelo relacional simplificado; relaciones discontinuas representan enlaces lógicos entre nodos, no claves foráneas remotas.

| Entidad | Responsabilidad / integridad |
| --- | --- |
| core.cuentas | PK número de cuenta; saldo NUMERIC(16,2) no negativo; FK cliente y tipo. |
| core.credenciales_bancarias | PK/FK cuenta; hash del PIN separado. |
| core.movimientos | UUID único; monto positivo; saldos anterior y posterior. |
| atm.inventario_efectivo | PK compuesta cajero/denominación; cantidad no negativa. |
| atm.transacciones / detalle_retiro | UUID de retiro; detalle por denominación. |
| movil.cuentas_fragmento / solicitudes | PK cuenta y UUID respectivamente; monto positivo. |
| dtm_control.decisiones / aplicadas | Diario global CORE y marcadores de aplicación en participantes. |

El código de transferencia deriva un UUID distinto para el asiento de crédito con uuid5; así respeta la restricción UNIQUE de movimientos. El UUID original vincula la operación con su decisión y el registro remoto.

## 4. Diseño distribuido: FDW y replicación

## 4.1. Transparencia de ubicación

CORE utiliza postgres_fdw con servidores servidor_atm y servidor_movil, esquemas remoto_atm y remoto_movil y vistas bajo integrado. Las conexiones se autentican con sibad_link y TLS verify-full. Los consumidores consultan vistas sin especificar host o puerto.

SELECT * FROM integrado.v_cuentas_reconstruidas;
SELECT * FROM integrado.v_efectivo_atm;

## 4.2. Fragmentación vertical (F3)

MÓVIL almacena numero_cuenta, cedula y tipo_cuenta; CORE conserva saldo_real y pin_hash en tablas separadas. La clave común permite reconstruir atributos autorizados mediante INNER JOIN. El hash no se proyecta en la vista. CORE mantiene también los atributos generales originales: es una proyección vertical replicada, no una partición física estrictamente disjunta.

SELECT m.numero_cuenta, m.cedula, m.tipo_cuenta, c.saldo_real
FROM remoto_movil.cuentas_fragmento m
JOIN core.cuentas c USING (numero_cuenta);

## 4.3. Replicación lógica

Se materializó la proyección en CORE bajo movil.cuentas_fragmento y se mantuvo con disparadores sobre cuentas, clientes y tipos. La publicación pub_sibad_cuentas transmite altas, modificaciones y bajas a sub_sibad_cuentas en MÓVIL. El slot slot_sibad_movil retiene los cambios necesarios para el consumidor; la réplica es asíncrona y no constituye una copia completa de CORE.

-- CORE
SELECT slot_name, active FROM pg_replication_slots;
-- MÓVIL
SELECT subname, pid, received_lsn FROM pg_stat_subscription;

El equipo confirmó la propagación de una cuenta nueva y, tras restablecer la VPN, la actividad de la réplica. La comparación de claves mediante EXCEPT permite verificar omisiones o diferencias de proyección.

## 5. Coordinación de transacciones distribuidas

Figura 3. Flujo del DTM de acuerdo con dtm.py. El aborto antes de COMMIT se resuelve por recuperación.

El DTM usa conexiones psycopg directas a cada participante. PostgreSQL FDW se reserva para consultas: no prepara automáticamente transacciones remotas bajo 2PC [2]. El diario dtm_control.decisiones conserva UUID, datos, decisión y finalizada. Los marcadores dtm_control.aplicadas permiten comprobar los efectos confirmados.

El coordinador adquiere un advisory lock global; la API espera por ese bloqueo y vuelve a comprobar los fondos. Las filas de cuentas e inventario se bloquean con FOR UPDATE. Si la decisión COMMIT ya es durable, la recuperación debe completarla; no puede revertirla. Los fallos simulados en CLI terminan antes o después de la decisión con códigos 70/71.

## 6. Aplicaciones web integradas

Figura 4. Captura real: control central CORE, monitor, conciliación y recuperación.

CORE permite administración local, consulta de saldo, seguimiento por UUID, monitoreo y recuperación. La conciliación se consulta mediante el rol sibad_core_app. El botón de recuperación invoca el DTM; el endpoint de salud verifica la disponibilidad de CORE, no por sí solo la totalidad de participantes.

Figura 5. Captura real: administración de ATM y canal de autoservicio.

## 6. Aplicaciones web (continuación)

Figura 6. Captura real: banca móvil V2, fragmento A y solicitudes históricas.

ATM solicita cuenta, PIN, monto, cajero y UUID; el retiro actualiza saldo en CORE, inventario y detalle en ATM. MÓVIL permite consulta y transferencia, con débito y crédito en CORE y registro de solicitud confirmada en MÓVIL. Las solicitudes históricas no se procesan automáticamente.

Figura 7. Captura real: formulario de retiro y reintento por UUID. PIN enmascarado.

La interfaz permite generar un UUID con Nueva operación. Ante respuesta incierta, se conserva el mismo UUID y se consulta su estado antes de reintentar. El servidor valida coincidencia de datos y evita un segundo débito.

## 7. Pruebas académicas: F1 y F2

## 7.1. F1 — Concurrencia y doble gasto

El laboratorio comparó Read Committed con lectura seguida de escritura no protegida, bloqueo FOR UPDATE, Serializable y detección de deadlock. El equipo confirmó los cuatro escenarios. En la prueba real F13-01, ATM y MÓVIL solicitaron simultáneamente USD 100 sobre una cuenta con USD 100. Solo una operación fue confirmada y el saldo final fue cero (12/12 controles). No se dispone aquí de mediciones de espera por fila; la API también serializa solicitudes por advisory lock.

| Escenario | Criterio / resultado confirmado |
| --- | --- |
| Lectura y escritura sin protección | Laboratorio de pérdida de actualización. |
| FOR UPDATE / Serializable | Protección de saldo; laboratorio validado. |
| ATM vs. MÓVIL | Una autorización, otra rechazada/revertida; saldo 0. |
| Deadlock | Detección y aborto de una transacción en laboratorio. |

## 7.2. F2 — Transferencia inter-nodos y 2PC

Además de las transferencias del canal móvil, se construyó laboratorio_f13 en CORE y MÓVIL para ejecutar físicamente el débito y crédito en servidores distintos. Cada participante preparó su modificación; CORE registró la decisión global. El equipo confirmó 16/16 controles, incluida una desconexión de Hamachi antes de decidir COMMIT y la reversión posterior.

| Escenario | MÓVIL | CORE | Total |
| --- | --- | --- | --- |
| Inicial | $500 | $300 | $800 |
| F13-02A: COMMIT | $400 | $400 | $800 |
| F13-02B: ROLLBACK | $400 | $400 | $800 |

PREPARE TRANSACTION 'F13-02A-MOVIL';
COMMIT PREPARED 'F13-02A-MOVIL';
ROLLBACK PREPARED 'F13-02B-MOVIL';

Limitación: la prueba entre saldos físicamente separados fue coordinada manualmente con diario independiente. El DTM automatizado opera sobre CORE y el registro móvil, no sobre un saldo móvil autónomo. El rollback remoto se completó tras recuperar la red; no se afirma reversión inmediata mientras el nodo estaba inaccesible.

## 7. Pruebas académicas: F3 y F4

## 7.3. F3 — Reconstrucción y seguridad

Se verificó la reconstrucción de cuentas mediante FDW e INNER JOIN y la replicación de la proyección. Las tres conexiones pgAdmin reportaron ssl=true según el equipo. Los atributos sensibles permanecen en CORE; el PIN se valida mediante función del DTM sin exponer su hash a los canales.

## 7.4. F4 — Optimización y balance consolidado

Se evaluó el empuje de predicados y agregaciones remotas mediante EXPLAIN. El objetivo es que ATM filtre o agrupe localmente antes de enviar resultados. La consulta siguiente permite identificar Remote SQL en el plan; la alternativa escalar evita transferir filas de inventario al CORE cuando el plan realiza el agregado remotamente.

EXPLAIN (VERBOSE, COSTS)
SELECT cajero_id, SUM(denominacion * cantidad) AS efectivo_total
FROM remoto_atm.inventario_efectivo GROUP BY cajero_id;

EXPLAIN (VERBOSE, COSTS)
SELECT SUM(denominacion * cantidad)
FROM remoto_atm.inventario_efectivo;

La primera consulta devuelve un subtotal por cajero; la segunda, un escalar. El equipo confirmó el pushdown durante la integración. No se conservan aquí cifras comparativas de latencia, bytes o CPU; no se inventan métricas de rendimiento. Para medirlas se recomienda EXPLAIN ANALYZE y medición de tráfico bajo carga representativa.

## Conciliación de retiros

La vista integrado.v_conciliacion_atm compara por UUID los retiros CORE y ATM mediante FULL OUTER JOIN y verifica cuenta y monto. La vista de discrepancias identifica faltantes o importes incompatibles. La vista resumen agrega diferencias netas y absolutas; esta última evita que errores de signo opuesto se compensen.

Figura 8. Captura real de conciliación: 5 retiros, USD 50 en CORE y ATM, diferencia 0.

## 8. Seguridad, resiliencia y verificación

| Control | Implementación |
| --- | --- |
| TLS | CA privada; certificados con SAN de IP VPN; verify-full; TLS 1.3 observado durante pruebas DTM. |
| Roles | sibad_admin administra; sibad_link lee FDW; sibad_repl replica; sibad_dtm coordina; roles web separados. |
| API | HTTPS en 8090; tokens por canal; CORE autorizado para monitor y recuperación. |
| PIN | Hash bcrypt inicial y validación mediante función; no se publican credenciales. |
| Red | Reglas firewall restringidas a pares Hamachi; web en loopback. |
| Persistencia | Volúmenes Docker, diario de decisiones y respaldos pg_dump/pg_dumpall. |

SELECT current_database(), current_user, ssl, version
FROM pg_stat_ssl WHERE pid = pg_backend_pid();
SELECT * FROM pg_prepared_xacts;
SELECT * FROM dtm_control.decisiones WHERE NOT finalizada;

## Resultados de pruebas complementarias

| Prueba | Resultado reportado |
| --- | --- |
| DTM-03 a DTM-08 | 14/14 controles: rechazo, fallos, recuperación, UUID, aislamiento, deadlock y conciliación. |
| F13-03 | Recuperación de COMMIT pendiente desde CORE web; conciliado, según equipo. |
| Recuperación de infraestructura | 13/13 controles tras reinicio ordenado: 7 contenedores, TCP, FDW, réplica y API. |
| pgAdmin | Tres servidores conectados; ssl=true en los tres, según equipo. |

La verificación de TLS confirma cifrado de sesión, no una auditoría de toda la política de certificados. El prototipo no ofrece alta disponibilidad automática: la caída de CORE o de la VPN puede detener operaciones distribuidas. Los administradores Docker pueden acceder a secretos del servicio; se requiere endurecimiento adicional antes de producción.

## 9. Incidencias técnicas habituales y solución

Se documentan incidencias efectivamente observadas durante el despliegue. No se incluyeron fallos inventados ni se atribuye una causa definitiva cuando solo se confirmó la recuperación.

## 9.1. PowerShell bloquea scripts locales

Síntoma: PSSecurityException / UnauthorizedAccess al ejecutar actualizar.ps1. Causa: política de ejecución de la sesión. Se habilitó temporalmente la ejecución del instalador de confianza, sin modificar la política permanente.

Set-ExecutionPolicy -Scope Process Bypass -Force
.\actualizar.ps1

## 9.2. Permisos insuficientes en conciliación

La consulta funcionaba en PostgreSQL, pero la web devolvía un mensaje genérico. Se comprobó que la ruta consulta las vistas con el rol web sibad_core_app, no con sibad_dtm. Se concedieron únicamente USAGE del esquema y SELECT de las vistas; la captura de la figura 8 confirma la solución.

Figura 9. Captura real del error de conciliación previo a la corrección.

GRANT USAGE ON SCHEMA integrado TO sibad_core_app;
GRANT SELECT ON integrado.v_conciliacion_atm,
  integrado.v_discrepancias_atm,
  integrado.v_resumen_conciliacion TO sibad_core_app;

## 9.3. Tiempo de espera del coordinador

Durante la migración a Hamachi, CORE y ATM respondían con TLS, pero MÓVIL agotaba la conexión. Las pruebas TCP y pg_isready fueron correctas. Se amplió connect_timeout de 5 a 30 segundos, se reconstruyó la imagen y se confirmaron los tres nodos sin pendientes. No se deshabilitó TLS.

## 9. Incidencias técnicas (continuación)

## 9.4. Interrupción SSL después de desconectar la VPN

Tras F13-02, CORE mostró unexpected EOF while reading al consultar servidor_movil. Los registros de MÓVIL mostraron fallos de conexión al publicador y EOF durante SSL. La conexión directa reprodujo el fallo; por tanto, no era exclusivo de la vista FDW. Se recuperó la comunicación después del apagado y del arranque ordenado Hamachi → Docker → contenedores. Se verificaron TCP, reconstrucción y replicación. La causa raíz exacta no quedó demostrada.

Test-NetConnection 192.0.2.30 -Port 5434
SELECT postgres_fdw_disconnect_all();
SELECT * FROM integrado.v_cuentas_reconstruidas;

## 9.5. Conexión y autenticación en pgAdmin

La primera configuración usó un nombre no resoluble (psql_17) y el puerto interno 5432. Se corrigieron IP, puerto y base. Posteriormente se rechazó la contraseña de sibad_admin de ATM; se utilizó el rol autorizado de lectura sibad_link y su propia contraseña. El timeout de pgAdmin se amplió a 60 segundos cuando la prueba TCP fue correcta. El equipo confirmó acceso y SSL en los tres nodos.

Figura 10. Captura real: nombre de host no resoluble en pgAdmin; contraseña enmascarada.

No se reinicializaron volúmenes ni se desactivaron certificados. Los valores de entorno POSTGRES_PASSWORD corresponden al arranque del contenedor y pueden no coincidir con una contraseña modificada posteriormente; no deben restablecerse credenciales a ciegas.

## 10. Operación, entrega y matriz de cumplimiento

## 10.1. Inicio y comprobación

Conectar primero Hamachi en las tres laptops y abrir Docker Desktop. Iniciar los contenedores existentes; comprobar estado, IP, monitor y conciliación. No usar docker compose down -v. Las interfaces web solo se abren localmente en sus puertos asignados.

docker start banco_core_central sibad_core_web-web-1 sibad_dtm_api
# En ATM
docker start banco_red_atm sibad_atm_web-web-1
# En MÓVIL
docker start banco_app_movil sibad_movil_web-web-1
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

## 10.2. Matriz de requisitos de la guía

| Criterio / ponderación | Evidencia y alcance |
| --- | --- |
| Arquitectura 5% | Tres nodos físicos, Docker bridge local, VPN, FDW. |
| F1 15% | Laboratorio de aislamiento y prueba simultánea; una operación autorizada. |
| F2 15% | DTM 2PC automático y laboratorio manual débito/crédito; automatización de saldo móvil pendiente. |
| F3 15% | Proyección replicada, INNER JOIN y TLS; CORE conserva atributos generales. |
| F4 15% | Pushdown y agregación remota confirmados; métricas de tráfico no documentadas. |
| Exposición 30% | Guion y consultas pgAdmin disponibles; evaluación a cargo del docente. |
| Informe 5% | Presente documento. |

## 10.3. Entregables y respaldo

Los paquetes originales contienen docker-compose.yml, DDL/DML inicial e instaladores; los paquetes FINAL contienen código web y API. La configuración VPN, los grants y SQL aplicados en las laptops deben consolidarse en el repositorio final sin .env, tokens, claves privadas, respaldos con datos ni credenciales. Se verificaron listados de respaldos, pero no se documenta una restauración completa. El repositorio publicado y un Compose integral actualizado no se han confirmado.

## 11. Conclusiones y referencias

## Conclusiones

1. El prototipo integra tres servidores independientes y ofrece acceso transparente a datos remotos, con separación funcional entre CORE, ATM y MÓVIL.
2. Las pruebas confirmadas evidencian prevención de doble gasto, idempotencia, conciliación y recuperación de operaciones con decisión persistente.
3. La replicación de atributos generales y el uso de TLS reducen la exposición de información sensible; los roles limitan las operaciones de cada canal.
4. La ejecución remota de agregados permite reducir el volumen de resultados enviados, aunque no se dispone de una evaluación cuantitativa bajo carga.
5. La demostración manual de 2PC entre saldos separados complementa el DTM automatizado; su integración completa constituye una mejora futura.

## Recomendaciones

Conservar la versión estable para la sustentación; consolidar scripts finales reproducibles; automatizar el laboratorio F2; documentar planes EXPLAIN y métricas; evaluar restauración y recuperación; endurecer privilegios, secretos, autenticación y alta disponibilidad. Completar los nombres legales de los integrantes antes de la entrega institucional.

## Referencias técnicas y fuentes del proyecto

[1] Universidad Laica Eloy Alfaro de Manabí. (2026). Guía técnica de especificaciones y casos de aplicación: Administración de Bases de Datos Distribuidas – 4B. Grupo 5.

[2] PostgreSQL Global Development Group. (s. f.). PostgreSQL 17: postgres_fdw. https://www.postgresql.org/docs/17/postgres-fdw.html

[3] PostgreSQL Global Development Group. (s. f.). PostgreSQL 17: PREPARE TRANSACTION. https://www.postgresql.org/docs/17/sql-prepare-transaction.html

[4] PostgreSQL Global Development Group. (s. f.). PostgreSQL 17: SSL Support. https://www.postgresql.org/docs/17/libpq-ssl.html

[5] Docker Inc. (s. f.). Bridge network driver. https://docs.docker.com/engine/network/drivers/bridge/

[6] Docker Inc. (s. f.). Port publishing and mapping. https://docs.docker.com/engine/network/port-publishing/

[7] Grupo 5. (2026). SIBAD-CORE.zip, SIBAD-ATM.zip, SIBAD-MOVIL.zip y paquetes SIBAD-*-FINAL.zip (código fuente); registros de pruebas y capturas compartidos durante el desarrollo.