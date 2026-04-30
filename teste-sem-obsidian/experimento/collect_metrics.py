"""
collect_metrics.py

Extrai tokens de arquivos JSONL gerados pelo Codex CLI e registra em results.csv.

Formato Codex JSONL (evento relevante):
    {"type": "turn.completed", "usage": {
        "input_tokens": N,
        "output_tokens": N,
        "cached_input_tokens": N
    }}

Fórmulas:
    effective_input = input_tokens + cached_input_tokens
    net_tokens      = effective_input + output_tokens

Por que effective_input inclui cache:
    Tokens em cache representam contexto real enviado — apenas com custo
    de API reduzido. Para comparar uso de contexto entre condições,
    contabilizar apenas input_tokens sub-representaria C1 (que se
    beneficia mais de cache por ter histórico repetido).
"""

import argparse
import json
import csv
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "experimento" / "results.csv"

HEADER = [
    "condition", "task", "rep",
    "input_tokens", "output_tokens", "cached_input_tokens",
    "effective_input", "net_tokens", "pytest_result",
]


# ── Parser JSONL do Codex ─────────────────────────────────────────────────────

def parse_jsonl(path: str) -> dict:
    """Acumula tokens de todos os eventos turn.completed de uma sessão."""
    totals = {"input_tokens": 0, "output_tokens": 0, "cached_input_tokens": 0}

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue

            # Formato Codex: evento turn.completed com usage aninhado
            if obj.get("type") == "turn.completed":
                usage = obj.get("usage", {})
                for key in totals:
                    totals[key] += int(usage.get(key, 0))
                continue

            # Fallback: linha plana com campos diretos (compatibilidade)
            for key in totals:
                if key in obj:
                    totals[key] += int(obj[key])

    totals["effective_input"] = totals["input_tokens"] + totals["cached_input_tokens"]
    totals["net_tokens"] = totals["effective_input"] + totals["output_tokens"]
    return totals


# ── Subcomando collect ────────────────────────────────────────────────────────

def collect(args):
    path = Path(args.file)
    if not path.exists():
        raise SystemExit(f"[ERRO] Arquivo não encontrado: {path}")

    metrics = parse_jsonl(str(path))
    exists = RESULTS.exists()

    with open(RESULTS, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(HEADER)

        writer.writerow([
            args.condition,
            args.task,
            args.rep,
            metrics["input_tokens"],
            metrics["output_tokens"],
            metrics["cached_input_tokens"],
            metrics["effective_input"],
            metrics["net_tokens"],
            args.pytest_result,
        ])

    print(f"\n[{args.condition}] {args.task} rep{args.rep}")
    print(f"  input_tokens:       {metrics['input_tokens']:>8}")
    print(f"  cached_input:       {metrics['cached_input_tokens']:>8}")
    print(f"  output_tokens:      {metrics['output_tokens']:>8}")
    print(f"  ─────────────────────────────")
    print(f"  effective_input:    {metrics['effective_input']:>8}")
    print(f"  net_tokens:         {metrics['net_tokens']:>8}")
    print(f"  pytest_result:      {args.pytest_result}")
    print(f"\n  Registrado em {RESULTS}")


# ── Subcomando summary ────────────────────────────────────────────────────────

def summary(_args=None):
    if not RESULTS.exists():
        print("Nenhum resultado ainda. Execute collect primeiro.")
        return

    rows = []
    with open(RESULTS, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            row["net_tokens"] = int(row["net_tokens"])
            rows.append(row)

    if not rows:
        print("results.csv vazio.")
        return

    # Tabela por condição + tarefa
    groups = defaultdict(list)
    for r in rows:
        groups[(r["condition"], r["task"])].append(r["net_tokens"])

    print(f"\n{'Condição':<6} {'Tarefa':<6} {'N':>4} {'Média':>10} {'StdDev':>10}")
    print("─" * 45)
    for (cond, task), values in sorted(groups.items()):
        mean = statistics.mean(values)
        std = statistics.stdev(values) if len(values) > 1 else 0.0
        print(f"{cond:<6} {task:<6} {len(values):>4} {mean:>10.1f} {std:>10.1f}")

    # Token savings C3 vs C1
    c1 = defaultdict(list)
    c3 = defaultdict(list)
    for r in rows:
        if r["condition"] == "C1":
            c1[r["task"]].append(r["net_tokens"])
        elif r["condition"] == "C3":
            c3[r["task"]].append(r["net_tokens"])

    if c1 and c3:
        print(f"\n{'Tarefa':<6} {'C1 média':>10} {'C3 média':>10} {'Savings%':>10}")
        print("─" * 40)
        for task in sorted(c1.keys()):
            if task in c3:
                m1 = statistics.mean(c1[task])
                m3 = statistics.mean(c3[task])
                saving = (m1 - m3) / m1 * 100 if m1 > 0 else 0
                print(f"{task:<6} {m1:>10.1f} {m3:>10.1f} {saving:>9.1f}%")

    # Taxa de sucesso
    pass_counts = defaultdict(int)
    total_counts = defaultdict(int)
    for r in rows:
        cond = r["condition"]
        total_counts[cond] += 1
        if r.get("pytest_result") == "PASS":
            pass_counts[cond] += 1

    print(f"\n{'Condição':<6} {'PASS':>6} {'Total':>6} {'Taxa':>8}")
    print("─" * 30)
    for cond in sorted(total_counts):
        t = total_counts[cond]
        p = pass_counts[cond]
        print(f"{cond:<6} {p:>6} {t:>6} {p/t*100:>7.1f}%")


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Coleta métricas de tokens do Codex CLI")
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser("collect")
    p.add_argument("--file", required=True, help="Caminho para o .jsonl da sessão")
    p.add_argument("--condition", required=True, choices=["C1", "C2", "C3"])
    p.add_argument("--task", required=True, choices=[f"S{i}" for i in range(1, 7)])
    p.add_argument("--rep", required=True, type=int)
    p.add_argument("--pytest-result", required=True, choices=["PASS", "FAIL", "N/A"])

    sub.add_parser("summary")

    args = parser.parse_args()

    if args.cmd == "collect":
        collect(args)
    elif args.cmd == "summary":
        summary()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
