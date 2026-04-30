#!/usr/bin/env bash
set -euo pipefail

CONFIG_DIR="${HOME}/.codex"
CONFIG_FILE="${CONFIG_DIR}/config.json"
BACKUP_FILE="${CONFIG_DIR}/config.json.bak"

mkdir -p "$CONFIG_DIR"

if [[ -f "$CONFIG_FILE" ]]; then
  cp "$CONFIG_FILE" "$BACKUP_FILE"
  echo "Backup criado em: $BACKUP_FILE"
fi

cat > "$CONFIG_FILE" <<EOF
{
  "profiles": {
    "experiment": {
      "sandbox": "workspace-write",
      "approval_policy": "never"
    }
  },
  "active_profile": "experiment"
}
EOF

echo "Configuração isolada aplicada ao Codex."