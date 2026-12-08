# SIBAD BANK V2.0

**Sistema Bancario de Administración Distribuida** — ULEAM · Grupo 5 · Administración de Bases de Datos Distribuidas. Prototipo académico con datos ficticios.

## Arquitectura

```mermaid
flowchart TD
 CORE[CORE web :8081] --> DTM[API DTM HTTPS :8090]
 ATM[ATM web :8082] --> DTM
 MOVIL[Móvil web :8083] --> DTM
 DTM --> C[(PostgreSQL CORE :5433)]
 DTM --> A[(PostgreSQL ATM :5433)]
 DTM --> M[(PostgreSQL MÓVIL :5434)]
 C -->|FDW| A
 C -->|FDW y replicación lógica| M
```

Tres equipos físicos, Docker bridge local, VPN Hamachi entre hosts, PostgreSQL 17, Python/FastAPI, TLS y roles de acceso.

## Organización

| Carpeta | Contenido |
|---|---|
| [01-CORE](01-CORE) | Base central, versiones web y actualización final |
| [02-ATM](02-ATM) | Inventario, retiros, aplicaciones y SQL |
| [03-MOVIL](03-MOVIL) | Fragmento de cuentas, solicitudes y aplicaciones |
| [04-DTM](04-DTM) | Coordinador 2PC, API HTTPS y preparación de roles |
| [05-BASES-DE-DATOS](05-BASES-DE-DATOS) | Guía de integración y consultas SQL |
| [06-PRUEBAS](06-PRUEBAS) | Laboratorios ejecutables y matriz F1–F4 |
| [07-DOCUMENTACION](07-DOCUMENTACION) | Informe y guía en versión textual pública |
| [08-EVIDENCIAS](08-EVIDENCIAS) | Capturas reales seleccionadas y resultados |
| [09-SCRIPTS](09-SCRIPTS) | Guía de puesta en marcha y diagnóstico |

## Instalación y evaluación

Leer [la guía de instalación](09-SCRIPTS/README.md). Los paquetes web FINAL son actualizaciones de instalaciones v1.2, no instaladores autónomos. Los scripts históricos están conservados para reproducibilidad; no ejecutar todas las versiones sobre una instalación funcional. Las IP 192.0.2.10/20/30 son ejemplos reservados para documentación y deben sustituirse por direcciones reales de la VPN **en una copia local no publicada**. Los certificados deben incluir esas IP reales en SAN. No publicar secretos.

## Resultados y alcance

- F1: una sola operación consume los $100 disponibles; la otra se rechaza o revierte.
- F2: 2PC automatizado para operaciones bancarias; laboratorio manual separado para débito MÓVIL y crédito CORE, capital $800 conservado.
- F3: proyección vertical replicada, reconstrucción mediante FDW; no es partición física disjunta.
- F4: agregación remota y predicate pushdown demostrados según el equipo.
- Conciliación: cinco retiros por $50 en cada nodo y diferencia cero en la captura incluida.

La última validación del equipo confirmó siete contenedores, tres conexiones TLS y ausencia de discrepancias. No es un sistema bancario de producción. Esta copia pública no es un respaldo íntegro de las bases de datos instaladas: excluye datos, credenciales y configuraciones privadas; las instrucciones de integración física se documentan por separado. La publicación no implica una nueva ejecución de pruebas.
