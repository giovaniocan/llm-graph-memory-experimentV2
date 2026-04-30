#!/usr/bin/env bash
set -euo pipefail

SRC="/Users/giovaniocan/Documents/biopark/estudos/llm-graph-memory-experiment"
BASE="$HOME/experimentos-obsidian"

for DIR in "$BASE/teste-sem-obsidian" "$BASE/teste-com-obsidian"; do
  echo "== Limpando $DIR =="
  rm -rf "$DIR/api-projeto" "$DIR/prompts" "$DIR/experimento" "$DIR/setup" "$DIR/vault-template" \
         "$DIR/vaults" "$DIR/llm-graph-memory-experiment" "$DIR/exprimentos-obsidian" \
         "$DIR/.obsidian" "$DIR/.pytest_cache" "$DIR/.DS_Store"
  cp -R "$SRC/api-projeto" "$DIR/api-projeto"
  cp -R "$SRC/prompts" "$DIR/prompts"
  cp -R "$SRC/experimento" "$DIR/experimento"
  cp -R "$SRC/setup" "$DIR/setup"
  cp -R "$SRC/vault-template" "$DIR/vault-template"
  rm -f "$DIR/experimento/results.csv"
  rm -rf "$DIR/experimento/data"
  mkdir -p "$DIR/experimento/data"
  find "$DIR" -name '__pycache__' -type d -prune -exec rm -rf {} +
done

VAULT="$BASE/vault-experimento-grafo"
echo "== Resetando vault =="
find "$VAULT" -mindepth 1 -maxdepth 1 ! -name '.obsidian' -exec rm -rf {} +
cp -R "$SRC/vault-template/." "$VAULT/"
mkdir -p "$VAULT/sessoes"
rm -rf "$VAULT/vault-template" "$VAULT/ontologia/sessoes"
find "$VAULT" -name '__pycache__' -type d -prune -exec rm -rf {} +

echo "Reset concluido."
