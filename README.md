# experimentos-obsidian

Ambiente de experimento para comparar dois cenários de execução com OpenAI Codex em tarefas encadeadas de desenvolvimento:

- `teste-sem-obsidian`: cenário `C2`, sem memória externa
- `teste-com-obsidian`: cenário `C3`, com memória externa via Obsidian + MCP
- `vault-experimento-grafo`: vault do Obsidian usado como memória estruturada
- `runner`: scripts para executar, resetar e comparar os cenários

## Estrutura

```text
experimentos-obsidian/
├── README.md
├── .gitignore
├── runner/
│   ├── PASSO_A_PASSO.md
│   ├── reset_experimento.sh
│   ├── run_experimento.py
│   └── compare_results.py
├── teste-sem-obsidian/
│   ├── AGENTS.md
│   ├── api-projeto/
│   ├── prompts/
│   └── experimento/
├── teste-com-obsidian/
│   ├── AGENTS.md
│   ├── api-projeto/
│   ├── prompts/
│   └── experimento/
└── vault-experimento-grafo/
    ├── AGENTS.md
    ├── _meta/
    ├── ontologia/
    └── sessoes/
```

## Como reiniciar tudo

Para resetar os dois cenários e o vault para um estado limpo:

```bash
~/experimentos-obsidian/runner/reset_experimento.sh
```

Esse script:

- recopia `api-projeto`, `prompts`, `experimento`, `setup` e `vault-template` do projeto-fonte;
- limpa `results.csv`;
- limpa `experimento/data/`;
- reseta o vault em `vault-experimento-grafo/`.

## Como executar novamente

### 1. Cenário sem Obsidian

```bash
cd ~/experimentos-obsidian/teste-sem-obsidian
source .venv/bin/activate
python3 ~/experimentos-obsidian/runner/run_experimento.py --condition C2 --tasks S1 S2 S3 S4 S5 S6
```

### 2. Cenário com Obsidian + MCP

Pré-requisitos:

- Obsidian aberto com o vault `~/experimentos-obsidian/vault-experimento-grafo`
- plugin `Local REST API` instalado
- MCP `obsidian` já registrado no Codex

```bash
cd ~/experimentos-obsidian/teste-com-obsidian
source .venv/bin/activate
python3 ~/experimentos-obsidian/runner/run_experimento.py --condition C3 --tasks S1 S2 S3 S4 S5 S6
```

### 3. Comparar os resultados

```bash
python3 ~/experimentos-obsidian/runner/compare_results.py
```

## Resultados prévios

Os `results.csv` atualmente presentes em:

- `teste-sem-obsidian/experimento/results.csv`
- `teste-com-obsidian/experimento/results.csv`

correspondem a uma rodada piloto já executada.

Resumo da rodada piloto:

- `C2` médio: `679648.8` net tokens
- `C3` médio: `988513.7` net tokens
- economia média calculada: `-45.4%`

Leitura correta desses resultados:

- o cenário com Obsidian + MCP ficou mais caro na maior parte das tarefas;
- a tarefa `S4` foi a única com ganho de tokens nessa rodada;
- todos os testes ficaram como `FAIL`, então essa rodada deve ser tratada como piloto exploratório, não como resultado conclusivo.

## O que é versionado

Este repositório foi preparado para subir ao GitHub com foco em reprodutibilidade.

É recomendado versionar:

- scripts do `runner/`
- `AGENTS.md` dos dois cenários
- `results.csv`
- estrutura do vault

É recomendado não versionar:

- `.venv/`
- caches
- JSONL brutos de `experimento/data/`

## Observação

Se quiser publicar uma rodada nova sem misturar com a piloto, rode primeiro:

```bash
~/experimentos-obsidian/runner/reset_experimento.sh
```

e depois execute novamente os dois cenários.
