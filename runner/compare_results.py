from __future__ import annotations

import csv
import statistics
from pathlib import Path

BASE = Path.home() / "experimentos-obsidian"
C2_FILE = BASE / "teste-sem-obsidian" / "experimento" / "results.csv"
C3_FILE = BASE / "teste-com-obsidian" / "experimento" / "results.csv"
TASKS = [f"S{i}" for i in range(1, 7)]


def load(path: Path) -> list[dict]:
    if not path.exists():
        raise SystemExit(f"Arquivo nao encontrado: {path}")
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    c2 = load(C2_FILE)
    c3 = load(C3_FILE)

    print("=== COMPARACAO FINAL C2 vs C3 ===")
    for task in TASKS:
        v2 = [int(r["net_tokens"]) for r in c2 if r["task"] == task]
        v3 = [int(r["net_tokens"]) for r in c3 if r["task"] == task]
        if v2 and v3:
            m2 = statistics.mean(v2)
            m3 = statistics.mean(v3)
            econ = ((m2 - m3) / m2 * 100) if m2 else 0
            print(f"{task}: sem_obsidian={m2:.1f} | com_obsidian={m3:.1f} | economia={econ:.1f}%")

    all_c2 = [int(r["net_tokens"]) for r in c2]
    all_c3 = [int(r["net_tokens"]) for r in c3]
    if all_c2 and all_c3:
        m2 = statistics.mean(all_c2)
        m3 = statistics.mean(all_c3)
        econ = ((m2 - m3) / m2 * 100) if m2 else 0
        print(f"\nMEDIA GERAL: sem_obsidian={m2:.1f} | com_obsidian={m3:.1f} | economia={econ:.1f}%")


if __name__ == "__main__":
    main()
