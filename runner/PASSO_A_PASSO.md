# Passo A Passo

Use apenas estas pastas:

- `~/experimentos-obsidian/teste-sem-obsidian`
- `~/experimentos-obsidian/teste-com-obsidian`
- `~/experimentos-obsidian/vault-experimento-grafo`
- `~/experimentos-obsidian/runner`

Os cenários foram limpos para manter apenas:

- `AGENTS.md`
- `api-projeto/`
- `prompts/`
- `experimento/`

## Ordem recomendada

1. Se quiser zerar tudo novamente, rode `reset_experimento.sh`.
2. Ative a `venv` de cada cenario e confirme que as dependencias continuam instaladas.
3. Rode todo o cenario `C2` antes de configurar MCP.
4. Abra o vault no Obsidian.
5. Instale o plugin `Local REST API`.
6. Registre o servidor MCP `obsidian` no Codex.
7. Rode todo o cenario `C3`.
8. Compare os resultados com `compare_results.py`.

## Reset rapido

```bash
~/experimentos-obsidian/runner/reset_experimento.sh
```

## Runner principal

### Cenario sem Obsidian

```bash
cd ~/experimentos-obsidian/teste-sem-obsidian
source .venv/bin/activate
python3 ~/experimentos-obsidian/runner/run_experimento.py --condition C2 --tasks S1 S2 S3 S4 S5 S6
```

### Cenario com Obsidian + MCP

```bash
cd ~/experimentos-obsidian/teste-com-obsidian
source .venv/bin/activate
python3 ~/experimentos-obsidian/runner/run_experimento.py --condition C3 --tasks S1 S2 S3 S4 S5 S6
```

### Comparacao final

```bash
python3 ~/experimentos-obsidian/runner/compare_results.py
```
