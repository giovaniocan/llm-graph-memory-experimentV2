#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 3 ]]; then
  echo "Uso: bash experimento/run_session.sh <C1|C2|C3> <S1..S6> <rep>"
  exit 1
fi

COND="$1"
TASK="$2"
REP="$3"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROMPT_FILE="$ROOT/prompts/${TASK}.md"
DATA_DIR="$ROOT/experimento/data"
DEFAULT_VAULT_DIR="$HOME/vaults/experimento-grafo"
VAULT_DIR="${EXPERIMENT_VAULT_DIR:-$DEFAULT_VAULT_DIR}"

mkdir -p "$DATA_DIR"

echo "======================================"
echo "Sessão do experimento"
echo "Condição : $COND"
echo "Tarefa   : $TASK"
echo "Repetição: $REP"
echo "======================================"

if [[ ! -f "$PROMPT_FILE" ]]; then
  echo "Prompt não encontrado: $PROMPT_FILE"
  exit 1
fi

echo
echo "Prompt a utilizar:"
echo "--------------------------------------"
cat "$PROMPT_FILE"
echo "--------------------------------------"
echo

echo "Execute a tarefa no Codex CLI."
echo "Ao finalizar, informe o caminho do JSONL exportado."
read -r -p "Arquivo JSONL: " JSONL

if [[ ! -f "$JSONL" ]]; then
  echo "Arquivo não encontrado."
  exit 1
fi

DEST="$DATA_DIR/${COND}_${TASK}_rep${REP}.jsonl"
cp "$JSONL" "$DEST"

echo
echo "Executando teste alvo..."

cd "$ROOT"

pytest "api-projeto/tests/test_${TASK,,}.py" -q || true

read -r -p "Resultado do teste (PASS/FAIL): " RESULT

python3 experimento/collect_metrics.py collect \
  --file "$DEST" \
  --condition "$COND" \
  --task "$TASK" \
  --rep "$REP" \
  --pytest-result "$RESULT"

if [[ "$COND" == "C3" ]]; then
  if [[ ! -d "$VAULT_DIR" ]]; then
    echo
    echo "[AVISO] Vault não encontrado em: $VAULT_DIR"
    echo "Usando fallback interno: $ROOT/vault-template"
    VAULT_DIR="$ROOT/vault-template"
  fi

  echo
  echo "Informe os nós acessados no vault para atualizar o access_count."
  echo "Exemplo:"
  echo "  ontologia/arquitetura/api-fastapi.md ontologia/entidades/task.md"
  read -r -p "Nós acessados: " NODES_RAW

  if [[ -n "${NODES_RAW// }" ]]; then
    read -r -a NODES <<< "$NODES_RAW"
    python3 experimento/update_vault.py \
      --vault "$VAULT_DIR" \
      --nodes-accessed "${NODES[@]}" \
      --session "$TASK" \
      --rep "$REP"
  else
    python3 experimento/update_vault.py \
      --vault "$VAULT_DIR" \
      --session "$TASK" \
      --rep "$REP"
  fi
fi

echo
echo "Sessão registrada com sucesso."
