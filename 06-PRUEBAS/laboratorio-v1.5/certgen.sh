#!/bin/sh
set -eu
if [ -s /core/server.crt ] && [ -s /atm/server.crt ] && [ -s /movil/server.crt ] && [ -s /ca/ca.crt ]; then exit 0; fi
# Do not silently replace a partially existing PKI.
for d in /core /atm /movil /ca; do [ -z "$(ls -A "$d")" ] || { echo 'PKI incomplete; inspect volumes'; exit 1; }; done
umask 077
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj '/CN=SIBAD Lab CA' -keyout "$work/ca.key" -out /ca/ca.crt
chmod 644 /ca/ca.crt
for n in core atm movil; do
 openssl req -new -newkey rsa:2048 -nodes -subj "/CN=$n" -keyout "/$n/server.key" -out "$work/$n.csr"
 printf 'subjectAltName=DNS:%s\nextendedKeyUsage=serverAuth\n' "$n" > "$work/ext"
 openssl x509 -req -in "$work/$n.csr" -CA /ca/ca.crt -CAkey "$work/ca.key" -CAcreateserial -CAserial "$work/serial" -days 365 -extfile "$work/ext" -out "/$n/server.crt"
 chown postgres:postgres "/$n/server.key" "/$n/server.crt"
 chmod 600 "/$n/server.key"; chmod 644 "/$n/server.crt"
done
