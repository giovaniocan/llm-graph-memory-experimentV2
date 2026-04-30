#!/usr/bin/env bash
set -euo pipefail

echo "======================================"
echo " Verificação de Ambiente"
echo "======================================"

fail=0

check_cmd () {
  local cmd="$1"
  local label="$2"

  if command -v "$cmd" >/dev/null 2>&1; then
    echo "[OK] $label ($(command -v "$cmd"))"
  else
    echo "[ERRO] $label não encontrado"
    fail=1
  fi
}

check_python () {
  if command -v python3 >/dev/null 2>&1; then
    version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:3])))')
    major=$(python3 -c 'import sys; print(sys.version_info.major)')
    minor=$(python3 -c 'import sys; print(sys.version_info.minor)')

    if [[ "$major" -ge 3 && "$minor" -ge 11 ]]; then
      echo "[OK] Python $version"
    else
      echo "[ERRO] Python $version encontrado. Requerido: 3.11+"
      fail=1
    fi
  else
    echo "[ERRO] python3 não encontrado"
    fail=1
  fi
}

check_node () {
  if command -v node >/dev/null 2>&1; then
    echo "[OK] Node $(node -v)"
  else
    echo "[ERRO] Node.js não encontrado"
    fail=1
  fi
}

check_codex () {
  if command -v codex >/dev/null 2>&1; then
    echo "[OK] Codex CLI disponível"
  else
    echo "[AVISO] Codex CLI não encontrado no PATH"
  fi
}

check_file () {
  local file="$1"
  local label="$2"

  if [[ -f "$file" ]]; then
    echo "[OK] $label"
  else
    echo "[AVISO] $label ausente"
  fi
}

check_cmd git "Git"
check_python
check_cmd pip3 "pip3"
check_node
check_cmd npm "npm"
check_cmd pytest "pytest"
check_codex

check_file "CODEX.md" "Arquivo CODEX.md"
check_file "api-projeto/main.py" "Projeto FastAPI base"
check_file "experimento/run_session.sh" "Runner principal"

echo "--------------------------------------"

if [[ "$fail" -eq 1 ]]; then
  echo "Ambiente incompleto."
  exit 1
fi

echo "Ambiente validado com sucesso."