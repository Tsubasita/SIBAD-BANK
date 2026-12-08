# SIBAD CORE V1.3 - Laboratorio 2PC
Solo laptop CORE. No modifica V1.2, ni usa los servidores bancarios anteriores. Dos PostgreSQL 17 independientes, sin puertos publicados; diario SQLite persistente del DTM (no es un tercer nodo bancario). Cada saldo comienza en 1000 USD; se simula una transferencia CORE -> ATM, no un retiro físico ni la transferencia móvil exigida en la entrega final.

## Instalar
Extraer la carpeta, abrir PowerShell en ella, iniciar Docker Desktop y ejecutar `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\instalar.ps1`. Revisar el script antes de ejecutarlo. No borrar .env ni los volúmenes.

## Pruebas en orden (montos por defecto: 100)
```
docker compose run --rm --no-deps dtm status
docker compose run --rm --no-deps dtm commit
docker compose run --rm --no-deps dtm rollback
docker compose run --rm --no-deps dtm crash-before
docker compose run --rm --no-deps dtm status
docker compose run --rm --no-deps dtm recover
docker compose run --rm --no-deps dtm crash-after
docker compose run --rm --no-deps dtm status
docker compose run --rm --no-deps dtm recover
```
En un laboratorio nuevo: 1000/1000; commit 900/1100; rollback 900/1100; crash-before devuelve 70, quedan dos preparados y saldos anteriores visibles; recover revierte ambos. crash-after devuelve 71, CORE 800 y ATM 1100 con preparación pendiente; recover confirma ATM, 800/1200. El estado intermedio no constituye un saldo global confirmado. Repetir cambia los saldos; no reiniciar volúmenes para obtener valores de ejemplo. El fallo inducido es del coordinador, no un corte físico de red. Recuperar antes de detener el laboratorio. Nunca resolver manualmente los preparados ni borrar el diario. Si un nodo está caído, iniciar ambos con `docker compose up -d --wait core atm` y ejecutar recover. No usar down -v. El DTM serializa operaciones mediante flock en su volumen y registra COMMIT antes de confirmar cualquier participante. Solo un laboratorio local confiable, sin TLS ni alta disponibilidad; la recuperación requiere intervención por comando y el diario debe conservarse. No admite escrituras externas concurrentes en las tablas de laboratorio.

## Evidencias
Usar Start-Transcript -Path .\evidencia-2pc.txt antes de las pruebas y Stop-Transcript al finalizar. Consultas opcionales:
```
docker compose exec core psql -U lab_admin -d lab -c "SELECT * FROM pg_prepared_xacts;"
docker compose exec atm psql -U lab_admin -d lab -c "SELECT * FROM saldo;"
```
Detener después de recuperar: `docker compose stop core atm`. V1.2 sigue independiente.
