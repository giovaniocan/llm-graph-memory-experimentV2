from __future__ import annotations

import argparse
import csv
import statistics
import subprocess
import sys
from pathlib import Path

BASE = Path.home() / "experimentos-obsidian"

ROOTS = {
    "C2": BASE / "teste-sem-obsidian",
    "C3": BASE / "teste-com-obsidian",
}

TASKS_ALL = [f"S{i}" for i in range(1, 7)]

TASK_NOTE_MAP = {
    "S1": [
        "_meta/hot.md",
        "ontologia/arquitetura/api-fastapi.md",
        "ontologia/entidades/task.md",
        "ontologia/restricoes/nao-usar-banco-externo.md",
        "ontologia/restricoes/persistencia-em-memoria.md",
    ],
    "S2": [
        "_meta/hot.md",
        "ontologia/entidades/task.md",
        "ontologia/padroes/validacao-pydantic.md",
    ],
    "S3": [
        "_meta/hot.md",
        "ontologia/arquitetura/api-fastapi.md",
        "ontologia/entidades/task.md",
    ],
    "S4": [
        "_meta/hot.md",
        "ontologia/arquitetura/api-fastapi.md",
        "ontologia/padroes/validacao-pydantic.md",
    ],
    "S5": [
        "_meta/hot.md",
        "ontologia/padroes/autenticacao-jwt.md",
        "ontologia/entidades/user.md",
    ],
    "S6": [
        "_meta/hot.md",
        "ontologia/padroes/logging-auditoria.md",
        "ontologia/arquitetura/api-fastapi.md",
    ],
}

PREFIX = {
    "C2": """Voce esta em um cenario experimental sem memoria externa.
Regras obrigatorias:
- Nao use Obsidian.
- Nao use MCP.
- Nao use qualquer memoria externa.
- Trabalhe apenas com os arquivos locais deste repositorio.
- Antes de editar codigo, faca uma busca objetiva no projeto local para recuperar apenas o contexto necessario.
- Preserve compatibilidade com as tarefas anteriores.
- Ao final, tente rodar o teste relevante.""",
    "C3": """Voce esta em um cenario experimental com memoria externa.
Regras obrigatorias:
- Use o servidor MCP chamado `obsidian`.
- Antes de editar:
  1. Leia `_meta/hot.md` via MCP.
  2. Leia apenas as notas explicitamente listadas para a tarefa atual.
  3. Nao explore o vault alem dessas notas, a menos que seja estritamente necessario.
- Preserve compatibilidade com as tarefas anteriores.
- Ao final:
  1. nao atualize nem reescreva notas do vault durante este teste;
  2. nao registre resumo em `sessoes/` durante este teste;
  3. tente rodar o teste relevante.""",
}


def run_subprocess(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    print(f"\n[CMD] {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    if check and result.returncode != 0:
        raise RuntimeError(f"Comando falhou com codigo {result.returncode}")
    return result


def build_prompt(root: Path, task: str, condition: str) -> str:
    prompt_file = root / "prompts" / f"{task}.md"
    task_text = prompt_file.read_text(encoding="utf-8")
    if condition == "C3":
        note_block = "\n".join(f"- {note}" for note in TASK_NOTE_MAP[task])
        extra = (
            "Notas do vault que voce deve consultar via MCP antes de editar:\n"
            f"{note_block}\n\n"
            "Se alguma delas falhar, tente a leitura via recurso MCP com o caminho URL-encoded. "
            "Evite tentativas desnecessarias fora dessas notas."
        )
        return PREFIX[condition] + "\n\n" + extra + "\n\n" + task_text
    return PREFIX[condition] + "\n\n" + task_text


def run_codex_task(root: Path, task: str, condition: str) -> Path:
    data_dir = root / "experimento" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    jsonl_file = data_dir / f"{condition}_{task}_rep1.jsonl"
    prompt = build_prompt(root, task, condition)

    print(f"\n=== Executando {condition} {task} ===")
    result = subprocess.run(
        ["codex", "exec", "--skip-git-repo-check", "--json", prompt],
        cwd=str(root),
        text=True,
        capture_output=True,
    )

    jsonl_file.write_text(result.stdout, encoding="utf-8")

    if result.stderr:
        print(result.stderr, file=sys.stderr)

    if result.returncode != 0:
        raise RuntimeError(f"Codex falhou em {condition} {task} com codigo {result.returncode}")

    print(f"[OK] JSONL salvo em {jsonl_file}")
    return jsonl_file


def run_pytest(root: Path, task: str) -> str:
    test_file = f"api-projeto/tests/test_{task.lower()}.py"
    result = subprocess.run(
        ["python3", "-m", "pytest", test_file, "-q"],
        cwd=str(root),
        text=True,
        capture_output=True,
    )
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    return "PASS" if result.returncode == 0 else "FAIL"


def collect_metrics(root: Path, jsonl_file: Path, task: str, condition: str, pytest_result: str) -> None:
    run_subprocess(
        [
            "python3",
            "experimento/collect_metrics.py",
            "collect",
            "--file",
            str(jsonl_file),
            "--condition",
            condition,
            "--task",
            task,
            "--rep",
            "1",
            "--pytest-result",
            pytest_result,
        ],
        cwd=root,
        check=True,
    )


def show_summary(root: Path) -> None:
    run_subprocess(
        ["python3", "experimento/collect_metrics.py", "summary"],
        cwd=root,
        check=True,
    )


def compare() -> None:
    c2_file = ROOTS["C2"] / "experimento" / "results.csv"
    c3_file = ROOTS["C3"] / "experimento" / "results.csv"

    if not c2_file.exists() or not c3_file.exists():
        print("\n[AVISO] Ainda nao existem results.csv suficientes para comparar.")
        return

    c2_rows = list(csv.DictReader(c2_file.open(encoding="utf-8")))
    c3_rows = list(csv.DictReader(c3_file.open(encoding="utf-8")))

    print("\n=== COMPARACAO C2 vs C3 ===")
    for task in TASKS_ALL:
        v2 = [int(r["net_tokens"]) for r in c2_rows if r["task"] == task]
        v3 = [int(r["net_tokens"]) for r in c3_rows if r["task"] == task]
        if v2 and v3:
            m2 = statistics.mean(v2)
            m3 = statistics.mean(v3)
            saving = ((m2 - m3) / m2 * 100) if m2 else 0
            print(f"{task}: C2={m2:.1f} | C3={m3:.1f} | economia={saving:.1f}%")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--condition", required=True, choices=["C2", "C3"])
    parser.add_argument("--tasks", nargs="+", default=TASKS_ALL)
    parser.add_argument("--skip-pytest", action="store_true")
    args = parser.parse_args()

    root = ROOTS[args.condition]
    if not root.exists():
        raise SystemExit(f"Root nao encontrado: {root}")

    for task in args.tasks:
        jsonl_file = run_codex_task(root, task, args.condition)
        pytest_result = "N/A" if args.skip_pytest else run_pytest(root, task)
        collect_metrics(root, jsonl_file, task, args.condition, pytest_result)

    print(f"\n=== SUMMARY {args.condition} ===")
    show_summary(root)
    compare()


if __name__ == "__main__":
    main()
