#!/usr/bin/env bash
# Crea .env.v4.local: copia lo de Dify desde .env.v3.local y pide los datos de Google (no se ven al pegarlos).
set -euo pipefail
cd "$(dirname "$0")"
umask 077
[ -f .env.v3.local ] || { echo "No encuentro .env.v3.local"; exit 1; }
if [ -f .env.v4.local ]; then
  read -rp ".env.v4.local ya existe. ¿Reemplazarlo? (s/n) " r
  [ "$r" = "s" ] || exit 0
fi
read -rsp "Pega el ID de cliente de Google y Enter (no se ve): " ID; echo
read -rsp "Pega el secreto de Google y Enter (no se ve): " SECRETO; echo
ID="$(printf %s "$ID" | tr -d '[:space:]')"; SECRETO="$(printf %s "$SECRETO" | tr -d '[:space:]')"
case "$ID" in *.apps.googleusercontent.com) ;; *) echo "Ese ID no parece correcto (debe terminar en .apps.googleusercontent.com)"; exit 1;; esac
[ -n "$SECRETO" ] || { echo "El secreto quedó vacío"; exit 1; }
read -rp "Correos que entran en esta prueba, separados por coma: " CORREOS
read -rp "De esos, cuáles ven el panel /admin: " ADMIN
{
  grep -E '^(DIFY_APP_KEY|MARCAR_SUGERIDAS|PREGUNTAS_INICIALES)=' .env.v3.local
  echo "DEMO_MODE=false"
  echo "NEXTAUTH_URL=http://localhost:3004"
  echo "NEXTAUTH_SECRET=$(openssl rand -hex 32)"
  echo "GOOGLE_CLIENT_ID=$ID"
  echo "GOOGLE_CLIENT_SECRET=$SECRETO"
  echo "CORREOS_EQUIPO=$(printf %s "$CORREOS" | tr -d '[:space:]')"
  echo "CORREOS_ADMIN=$(printf %s "$ADMIN" | tr -d '[:space:]')"
  echo "CORREOS_PROFES="
  echo "PROFES_HASTA=2026-12-16"
} > .env.v4.local
echo "Listo: .env.v4.local creado."
