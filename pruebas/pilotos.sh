#!/usr/bin/env bash
# Despierta a Claude Code y a Codex, los de verdad, con un modelo de mentira: revisa que todavía acepten lo que les pide
# pilotos.py, que hagan un encargo de principio a fin y que no les quede nada más que su cabina. No usa ninguna cuenta ni
# gasta nada: los instala en una carpeta que borra al terminar. Pide Node y Python con dbus y gi.
#
#   pruebas/pilotos.sh                    las últimas versiones
#   CODEX=0.170.0 CLAUDE=2.1.300 pruebas/pilotos.sh
set -euo pipefail

aqui="$(cd "$(dirname "$0")" && pwd)"
temporal="$(mktemp -d)"
trap 'rm -rf "${temporal}"' EXIT
npm install --prefix "${temporal}" --no-audit --no-fund --loglevel error "@anthropic-ai/claude-code@${CLAUDE:-latest}" "@openai/codex@${CODEX:-latest}"
cd "${aqui}"
env -u LC_ALL -u LANGUAGE LANG=es_MX.UTF-8 ANDROMEDA_PRUEBA_PILOTOS="${temporal}/node_modules/.bin" "${PYTHON:-python3}" -B -W ignore::ResourceWarning -m unittest -v test_pilotos.LosDeVerdad
