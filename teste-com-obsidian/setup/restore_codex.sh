#!/usr/bin/env bash
set -euo pipefail

CONFIG_DIR="${HOME}/.codex"
CONFIG_FILE="${CONFIG_DIR}/config.json"
BACKUP_FILE="${CONFIG_DIR}/config.json.bak"

if [[ -f "$BACKUP_FILE" ]]; then
  mv "$BACKUP_FILE" "$CONFIG_FILE"
  echo "Configuração restaurada."
else
  echo "Nenhum backup encontrado."
fi