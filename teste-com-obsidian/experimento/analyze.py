"""
analyze.py

Gera análise completa dos resultados: tabela CSV e gráficos PNG.

Saídas em resultados/:
  - tabela.csv              — médias e token savings por condição e tarefa
  - graficos/fig1_token_growth.png   — crescimento de tokens por sessão
  - graficos/fig2_token_savings.png  — redução percentual C3 vs C1

Uso:
    python experimento/analyze.py
    python experimento/analyze.py --results experimento/results.csv
"""

import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS_FILE = ROOT / "experimento" / "results.csv"
OUT_DIR = ROOT / "resultados"

CONDITIONS = ["C1", "C2", "C3"]
TASKS = ["S1", "S2", "S3", "S4", "S5", "S6"]
LABELS = {
    "C1": "C1 — Baseline conversacional",
    "C2": "C2 — Reset sem memória",
    "C3": "C3 — Proposta ontológica",
}
COLORS = {"C1": "#e74c3c", "C2": "#3498db", "C3": "#2ecc71"}

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker as mticker
    HAS_MPL = True
except ImportError:
    HAS_MPL = False


# ── Carregamento ──────────────────────────────────────────────────────────────

def load(path: Path) -> list[dict]:
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            row["net_tokens"] = int(row["net_tokens"])
            rows.append(row)
    return rows


# ── Tabela CSV ────────────────────────────────────────────────────────────────

def build_summary_table(rows: list[dict]) -> list[list]:
    groups = defaultdict(list)
    for r in rows:
        groups[(r["condition"], r["task"])].append(r["net_tokens"])

    c1_means = {}
    c3_means = {}
    lines = [["condition", "task", "n", "mean", "std", "min", "max", "savings_vs_c1_pct"]]

    for cond in CONDITIONS:
        for task in TASKS:
            key = (cond, task)
            if key not in groups:
                continue
            values = groups[key]
            mean = statistics.mean(values)
            std = statistics.stdev(values) if len(values) > 1 else 0.0
            if cond == "C1":
                c1_means[task] = mean
            if cond == "C3":
                c3_means[task] = mean

            lines.append([cond, task, len(values), round(mean, 1),
                          round(std, 1), min(values), max(values), ""])

    # Preencher savings
    for row in lines[1:]:
        cond, task = row[0], row[1]
        if cond == "C3" and task in c1_means and task in c3_means:
            saving = (c1_means[task] - c3_means[task]) / c1_means[task] * 100
            row[-1] = round(saving, 1)

    return lines


def save_csv(lines: list[list], out_dir: Path):
    out = out_dir / "tabela.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(lines)
    print(f"  CSV salvo: {out}")


def print_summary(rows: list[dict]):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["condition"], r["task"])].append(r["net_tokens"])

    print(f"\n{'Cond.':<6} {'Tarefa':<6} {'N':>4} {'Média':>10} {'StdDev':>10}")
    print("─" * 42)
    for (cond, task), values in sorted(groups.items()):
        mean = statistics.mean(values)
        std = statistics.stdev(values) if len(values) > 1 else 0.0
        print(f"{cond:<6} {task:<6} {len(values):>4} {mean:>10.1f} {std:>10.1f}")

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
        for task in TASKS:
            if task in c1 and task in c3:
                m1 = statistics.mean(c1[task])
                m3 = statistics.mean(c3[task])
                s = (m1 - m3) / m1 * 100 if m1 > 0 else 0
                print(f"{task:<6} {m1:>10.1f} {m3:>10.1f} {s:>9.1f}%")


# ── Gráfico 1: crescimento de tokens por sessão ───────────────────────────────

def plot_growth(rows: list[dict], out_dir: Path):
    by_cond = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_cond[r["condition"]][r["task"]].append(r["net_tokens"])

    fig, ax = plt.subplots(figsize=(9, 5))

    for cond in CONDITIONS:
        if cond not in by_cond:
            continue
        tasks = [t for t in TASKS if t in by_cond[cond]]
        means = [statistics.mean(by_cond[cond][t]) for t in tasks]
        stds = [statistics.stdev(by_cond[cond][t]) if len(by_cond[cond][t]) > 1 else 0 for t in tasks]

        ax.plot(tasks, means, marker="o", label=LABELS[cond], color=COLORS[cond], linewidth=2)
        ax.fill_between(
            tasks,
            [m - s for m, s in zip(means, stds)],
            [m + s for m, s in zip(means, stds)],
            color=COLORS[cond], alpha=0.12,
        )

    ax.set_title("Consumo de tokens por tarefa e condição", fontsize=13)
    ax.set_xlabel("Tarefa")
    ax.set_ylabel("net_tokens (média ± desvio)")
    ax.legend(loc="upper left")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    path = out_dir / "graficos" / "fig1_token_growth.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"  Gráfico salvo: {path}")


# ── Gráfico 2: token savings C3 vs C1 ────────────────────────────────────────

def plot_savings(rows: list[dict], out_dir: Path):
    c1 = defaultdict(list)
    c3 = defaultdict(list)
    for r in rows:
        if r["condition"] == "C1":
            c1[r["task"]].append(r["net_tokens"])
        elif r["condition"] == "C3":
            c3[r["task"]].append(r["net_tokens"])

    tasks = [t for t in TASKS if t in c1 and t in c3]
    if not tasks:
        print("  [AVISO] Sem dados suficientes para fig2 (precisa de C1 e C3).")
        return

    savings = []
    for t in tasks:
        m1 = statistics.mean(c1[t])
        m3 = statistics.mean(c3[t])
        savings.append((m1 - m3) / m1 * 100 if m1 > 0 else 0)

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(tasks, savings, color=COLORS["C3"], alpha=0.85)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Token Savings de C3 em relação a C1 (%)", fontsize=13)
    ax.set_xlabel("Tarefa")
    ax.set_ylabel("Redução de tokens (%)")

    for bar, val in zip(bars, savings):
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.5,
                f"{val:.1f}%",
                ha="center", va="bottom", fontsize=9)

    path = out_dir / "graficos" / "fig2_token_savings.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"  Gráfico salvo: {path}")


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", default=str(RESULTS_FILE))
    args = parser.parse_args()

    results_path = Path(args.results)
    if not results_path.exists():
        raise SystemExit(f"[ERRO] {results_path} não encontrado. Execute collect_metrics.py primeiro.")

    rows = load(results_path)
    print(f"Registros carregados: {len(rows)}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    lines = build_summary_table(rows)
    save_csv(lines, OUT_DIR)
    print_summary(rows)

    if HAS_MPL:
        print("\n=== GRÁFICOS ===")
        plot_growth(rows, OUT_DIR)
        plot_savings(rows, OUT_DIR)
    else:
        print("\n[AVISO] matplotlib não instalado. Apenas CSV gerado.")
        print("  Instale com: pip install matplotlib")


if __name__ == "__main__":
    main()
