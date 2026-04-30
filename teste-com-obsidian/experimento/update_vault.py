"""
update_vault.py

Atualiza o vault Obsidian após cada sessão de C3:
  - Incrementa access_count no frontmatter dos nós acessados
  - Atualiza last_accessed
  - Reconstrói _meta/hot.md com os nós mais frequentes
  - Registra sessão em sessoes/

Por que automatizar:
    O agente pode esquecer de atualizar metadados ou fazê-lo de forma
    inconsistente. Um script externo garante que a frequência de acesso
    seja registrada de forma auditável, independente do comportamento do
    agente — eliminando essa variável dos resultados.

Uso:
    python experimento/update_vault.py --vault vault-template --nodes-accessed ontologia/arquitetura/api-fastapi.md
    python experimento/update_vault.py --vault vault-template --status
"""

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

HOT_THRESHOLD = 2       # access_count mínimo para entrar no hot.md
HOT_RECENCY_DAYS = 7    # último acesso dentro desse período também entra
HOT_MAX_NODES = 10      # máximo de entradas no hot.md


# ── Frontmatter helpers ───────────────────────────────────────────────────────

def read_field(content: str, field: str) -> str | None:
    m = re.search(rf"^{re.escape(field)}:\s*(.+)$", content, re.MULTILINE)
    return m.group(1).strip() if m else None


def set_field(content: str, field: str, value: str) -> str:
    pattern = rf"^({re.escape(field)}:).*$"
    new, n = re.subn(pattern, rf"\1 {value}", content, flags=re.MULTILINE)
    if n == 0:
        # Campo ausente: inserir após a primeira linha ---
        new = content.replace("---\n", f"---\n{field}: {value}\n", 1)
    return new


# ── Operações em nós ──────────────────────────────────────────────────────────

def increment_access(vault: Path, rel_path: str) -> dict | None:
    file = vault / rel_path
    if not file.exists():
        print(f"  [AVISO] Nó não encontrado: {rel_path}")
        return None

    content = file.read_text(encoding="utf-8")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    current = read_field(content, "access_count")
    new_count = int(current) + 1 if current and current.isdigit() else 1

    content = set_field(content, "access_count", str(new_count))
    content = set_field(content, "last_accessed", today)

    file.write_text(content, encoding="utf-8")
    print(f"  [+] {rel_path}: access_count={new_count}")
    return {"path": rel_path, "access_count": new_count, "last_accessed": today}


def rebuild_hot_md(vault: Path) -> int:
    """
    Reconstrói _meta/hot.md com os nós mais acessados.

    Critérios de inclusão:
      - access_count >= HOT_THRESHOLD, OU
      - acessado nos últimos HOT_RECENCY_DAYS dias
    """
    today = datetime.now(timezone.utc)
    nodes = []

    for md_file in vault.rglob("*.md"):
        if "_meta" in md_file.parts or md_file.name == "AGENTS.md":
            continue
        if md_file.name == "template-node.md":
            continue

        content = md_file.read_text(encoding="utf-8")
        count_str = read_field(content, "access_count")
        date_str = read_field(content, "last_accessed")

        if count_str is None:
            continue

        count = int(count_str) if count_str.isdigit() else 0
        days_since = 999
        if date_str:
            try:
                last = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                days_since = (today - last).days
            except ValueError:
                pass

        if count >= HOT_THRESHOLD or days_since <= HOT_RECENCY_DAYS:
            title_m = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
            nodes.append({
                "path": str(md_file.relative_to(vault)),
                "stem": md_file.stem,
                "title": title_m.group(1) if title_m else md_file.stem,
                "count": count,
                "days_since": days_since,
            })

    nodes.sort(key=lambda x: (-x["count"], x["days_since"]))
    nodes = nodes[:HOT_MAX_NODES]

    lines = [
        "---",
        f"gerado_em: {today.strftime('%Y-%m-%d')}",
        f"total_nos_quentes: {len(nodes)}",
        "---",
        "",
        "# Hot Nodes — Contexto de Alta Frequência",
        "",
        "> Injetar este arquivo no início de toda sessão C3.",
        "",
    ]

    if not nodes:
        lines.append("*Nenhum nó atingiu o threshold ainda.*")
    else:
        for node in nodes:
            recency = f"há {node['days_since']}d" if node["days_since"] < 999 else "?"
            lines.append(
                f"- [[{node['stem']}]] — {node['title']} "
                f"(acessos: {node['count']}, último: {recency})"
            )
            lines.append(f"  `{node['path']}`")
            lines.append("")

    hot_path = vault / "_meta" / "hot.md"
    hot_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n  hot.md reconstruído: {len(nodes)} nó(s) quentes")
    return len(nodes)


def register_session(vault: Path, session: str, rep: int, nodes: list[str]):
    """Grava resumo de sessão em sessoes/ e access_log.jsonl."""
    folder = vault / "sessoes"
    folder.mkdir(parents=True, exist_ok=True)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    note = folder / f"{session}_rep{rep}.md"
    note.write_text(
        f"---\nsessao: {session}\nrep: {rep}\ndata: {today}\nnos_acessados: {nodes}\n---\n\n"
        f"# Sessão {session} rep{rep}\n\nData: {today}\n\n"
        f"## Nós acessados\n\n" +
        "\n".join(f"- [[{Path(n).stem}]]" for n in nodes) + "\n",
        encoding="utf-8",
    )
    print(f"  Sessão registrada: {note}")

    log = vault / "_meta" / "access_log.jsonl"
    entry = {"date": today, "session": session, "rep": rep, "nodes": nodes}
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def cmd_status(vault: Path):
    print(f"\nEstado do vault: {vault}\n")
    print(f"{'Nó':<55} {'count':>6} {'last_accessed':>14}")
    print("─" * 80)

    nodes = []
    for md_file in vault.rglob("*.md"):
        if "_meta" in md_file.parts or md_file.name in ("AGENTS.md", "template-node.md"):
            continue
        content = md_file.read_text(encoding="utf-8")
        count = read_field(content, "access_count") or "0"
        last = read_field(content, "last_accessed") or "?"
        rel = str(md_file.relative_to(vault))
        nodes.append((rel, int(count) if count.isdigit() else 0, last))

    for rel, count, last in sorted(nodes, key=lambda x: -x[1]):
        print(f"{rel:<55} {count:>6} {last:>14}")

    print(f"\nTotal: {len(nodes)} nó(s)")


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Atualiza vault Obsidian após sessão C3")
    parser.add_argument("--vault", required=True, help="Caminho para o vault-template ou vault copiado")
    parser.add_argument("--nodes-accessed", nargs="*", default=[], metavar="NODE")
    parser.add_argument("--session", default="?", help="ID da tarefa (S1..S6)")
    parser.add_argument("--rep", default=1, type=int)
    parser.add_argument("--status", action="store_true", help="Exibir estado atual e sair")

    args = parser.parse_args()
    vault = Path(args.vault).expanduser().resolve()

    if not vault.exists():
        raise SystemExit(f"[ERRO] Vault não encontrado: {vault}")

    if args.status:
        cmd_status(vault)
        return

    if args.nodes_accessed:
        print(f"\nAtualizando {len(args.nodes_accessed)} nó(s):")
        for node in args.nodes_accessed:
            increment_access(vault, node)
        register_session(vault, args.session, args.rep, args.nodes_accessed)
    else:
        print("[AVISO] Nenhum nó informado. Reconstruindo apenas hot.md.")

    rebuild_hot_md(vault)
    print("\n[OK] Vault atualizado.")


if __name__ == "__main__":
    main()
