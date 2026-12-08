# SIBAD LAB V1.5 — integración local experimental
Instalar solo en CORE, carpeta nueva SIBAD-LAB-v1.5. No modifica V1.0–1.4. Requiere Docker Desktop Linux containers y acceso a Internet para construir imágenes. Ejecutar `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\instalar.ps1`. No utilizar `down -v`. Puerto web fijo 8095 (si ocupado, editar solo puerto host en compose.yml). Usuario operador, contraseña WEB_PASSWORD de .env. HTTP solo en loopback; TLS verify-full para PostgreSQL interno, no HTTPS web. Certificados locales de laboratorio, vigencia 365 días; no PKI productiva. No publicar .env. `probar.ps1` verifica FDW/fragmentación/conciliación y TLS, rechazo de conexiones sin TLS, permisos y replicación lógica de catálogo CORE→MÓVIL (inserta una fila de prueba nueva cada ejecución). Revisar Remote SQL manualmente. El DTM usa carteras separadas de los datos de fragmentación, $1000 por nodo al inicio. CORE→ATM es transferencia entre carteras de prueba, no dispensación real. MÓVIL→CORE prueba débito y crédito distribuidos; no usa las cuentas de clientes de V1.2. No integra todavía las interfaces físicas ni demuestra el doble gasto entre canales. Solo un coordinador, bloqueo local y SQLite persistente; no borrar el volumen state. Si falla una conexión, recuperar antes de repetir. No resolver manualmente PREPARED sin consultar diario. CLI:
```
docker compose run --rm --no-deps app python app.py status
docker compose run --rm --no-deps app python app.py commit
docker compose run --rm --no-deps app python app.py rollback
docker compose run --rm --no-deps app python app.py before
# salida 70 intencional
docker compose run --rm --no-deps app python app.py recover
docker compose run --rm --no-deps app python app.py after
# salida 71 intencional
docker compose run --rm --no-deps app python app.py recover
```
Esperado (instalación nueva, sin operaciones web): CORE 1200, MÓVIL 800, ATM 1000; total 3000, cero preparadas, decisiones finalizadas. Capturar con Start-Transcript/Stop-Transcript, no imprimir .env. No ejecutar fallos simultáneamente. El laboratorio usa roles separados para FDW, replicación y DTM; admin solo para configuración y consultas de validación. No se ha ejecutado Docker en el entorno de creación. V2.0 requiere IPs reales, certificados adecuados, reglas firewall, integración con aplicaciones existentes y pruebas por canal.
