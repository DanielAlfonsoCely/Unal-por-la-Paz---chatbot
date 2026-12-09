#!/usr/bin/env bash
# Crea .env.v5.local (UI v5 de prueba): pide la clave de API de la app "Chatflow v4" de Dify (no se ve al pegarla).
set -euo pipefail
cd "$(dirname "$0")"
umask 077
if [ -f .env.v5.local ]; then
  read -rp ".env.v5.local ya existe. ¿Reemplazarlo? (s/n) " r
  [ "$r" = "s" ] || exit 0
fi
read -rsp "Pega la clave de API de la app Chatflow v4 (empieza por app-) y Enter (no se ve): " CLAVE; echo
CLAVE="$(printf %s "$CLAVE" | tr -d '[:space:]')"
case "$CLAVE" in app-*) ;; *) echo "Esa clave no parece de una app de Dify (debe empezar por app-)"; exit 1;; esac
{
  echo "DIFY_APP_KEY=$CLAVE"
  echo "DEMO_MODE=false"
  echo "PREGUNTAS_INICIALES=4"
} > .env.v5.local
echo "Listo: .env.v5.local creado."
