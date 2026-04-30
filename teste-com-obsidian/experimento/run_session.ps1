# run_session.ps1
# Ponto de entrada para cada execução do experimento no Windows.
#
# Uso:
#   .\experimento\run_session.ps1 -Condition C1 -Task S1 -Rep 1
#   .\experimento\run_session.ps1 C3 S6 2
#
# Ou via wrapper na raiz:
#   .\run_session.ps1 C1 S1 1

param(
    [Parameter(Mandatory=$true, Position=0)]
    [ValidateSet("C1","C2","C3")]
    [string]$Condition,

    [Parameter(Mandatory=$true, Position=1)]
    [ValidateSet("S1","S2","S3","S4","S5","S6")]
    [string]$Task,

    [Parameter(Mandatory=$true, Position=2)]
    [int]$Rep
)

$ErrorActionPreference = "Stop"

$Root       = Split-Path (Split-Path $MyInvocation.MyCommand.Path -Parent) -Parent
$PromptFile = Join-Path $Root "prompts\$Task.md"
$DataDir    = Join-Path $Root "experimento\data"
$ApiDir     = Join-Path $Root "api-projeto"
$TestFile   = Join-Path $ApiDir "tests\test_$($Task.ToLower()).py"
$VaultDir   = Join-Path $Root "vault-template"

New-Item -ItemType Directory -Force -Path $DataDir | Out-Null

Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "  Condição : $Condition" -ForegroundColor Cyan
Write-Host "  Tarefa   : $Task" -ForegroundColor Cyan
Write-Host "  Repetição: $Rep" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path $PromptFile)) {
    Write-Host "[ERRO] Prompt não encontrado: $PromptFile" -ForegroundColor Red
    exit 1
}

# Mostrar prompt
Write-Host "PROMPT:" -ForegroundColor Yellow
Write-Host "--------------------------------------"
Get-Content $PromptFile
Write-Host "--------------------------------------"
Write-Host ""

# Instruções por condição
switch ($Condition) {
    "C1" {
        Write-Host "INSTRUÇÃO [C1 — Baseline conversacional]:" -ForegroundColor Yellow
        Write-Host ""
        if ($Task -eq "S1") {
            Write-Host "  Inicie UMA NOVA sessão no Codex."
        } else {
            Write-Host "  CONTINUE NA MESMA SESSÃO da tarefa anterior."
            Write-Host "  O histórico deve estar acumulado desde S1."
        }
        Write-Host "  Envie o prompt acima exatamente como está."
        Write-Host ""
    }
    "C2" {
        Write-Host "INSTRUÇÃO [C2 — Reset sem memória]:" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "  Inicie UMA NOVA sessão no Codex."
        Write-Host "  Envie apenas o prompt, sem contexto adicional."
        Write-Host "  Feche a sessão ao terminar."
        Write-Host ""
    }
    "C3" {
        Write-Host "INSTRUÇÃO [C3 — Proposta ontológica]:" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "  Inicie UMA NOVA sessão no Codex."
        Write-Host ""
        Write-Host "  Conteúdo atual do hot.md (injetar ANTES do prompt):"
        Write-Host "  ──────────────────────────────────────"
        Get-Content (Join-Path $VaultDir "_meta\hot.md") -ErrorAction SilentlyContinue
        Write-Host "  ──────────────────────────────────────"
        Write-Host ""
        Write-Host "  Envie: [conteúdo do hot.md] + [prompt acima]."
        Write-Host "  Feche a sessão ao terminar."
        Write-Host ""
    }
}

Read-Host "Pressione ENTER quando a sessão Codex tiver sido concluída"
Write-Host ""

# Localizar JSONL
Write-Host "COPIANDO JSONL DA SESSÃO:" -ForegroundColor Yellow
$JsonlPath = Read-Host "Informe o caminho completo do arquivo JSONL"

if (-not (Test-Path $JsonlPath)) {
    Write-Host "[ERRO] Arquivo não encontrado: $JsonlPath" -ForegroundColor Red
    exit 1
}

$Dest = Join-Path $DataDir "${Condition}_${Task}_rep${Rep}.jsonl"
Copy-Item $JsonlPath $Dest -Force
Write-Host "  [OK] Copiado para: $Dest" -ForegroundColor Green
Write-Host ""

# Executar pytest
Write-Host "EXECUTANDO TESTES ($Task):" -ForegroundColor Yellow
$PytestResult = "N/A"

if (Test-Path $TestFile) {
    Push-Location $ApiDir
    try {
        python -m pytest $TestFile -v --tb=short
        $PytestResult = "PASS"
        Write-Host "  [PASS]" -ForegroundColor Green
    } catch {
        $PytestResult = "FAIL"
        Write-Host "  [FAIL]" -ForegroundColor Red
    }
    Pop-Location
} else {
    Write-Host "  Arquivo de teste não encontrado: $TestFile"
    $PytestResult = Read-Host "Resultado manual (PASS/FAIL/N/A)"
}

Write-Host ""

# Coletar métricas
Write-Host "COLETANDO MÉTRICAS:" -ForegroundColor Yellow
$VaultOverhead = 0
if ($Condition -eq "C3") {
    $VaultOverhead = Read-Host "Tokens gastos na manutenção do vault (0 se não mensurado)"
    if (-not $VaultOverhead) { $VaultOverhead = 0 }
}

python (Join-Path $Root "experimento\collect_metrics.py") collect `
    --file $Dest `
    --condition $Condition `
    --task $Task `
    --rep $Rep `
    --pytest-result $PytestResult

Write-Host ""

# Atualizar vault (apenas C3)
if ($Condition -eq "C3") {
    Write-Host "ATUALIZAÇÃO DO VAULT (C3):" -ForegroundColor Yellow
    Write-Host "  Informe os nós acessados (caminhos relativos ao vault)."
    Write-Host "  Deixe em branco e pressione ENTER para encerrar."
    Write-Host ""

    $Nodes = @()
    while ($true) {
        $Node = Read-Host "  Nó acessado"
        if (-not $Node) { break }
        $Nodes += $Node
    }

    $NodeArgs = if ($Nodes.Count -gt 0) { $Nodes | ForEach-Object { "--nodes-accessed"; $_ } } else { @() }

    python (Join-Path $Root "experimento\update_vault.py") `
        --vault $VaultDir `
        --session $Task `
        --rep $Rep `
        @NodeArgs
}

Write-Host ""
Write-Host "======================================" -ForegroundColor Green
Write-Host "  Sessão $Condition $Task rep$Rep concluída." -ForegroundColor Green
Write-Host "======================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Resumo: python experimento\collect_metrics.py summary"
Write-Host "  Próxima: .\experimento\run_session.ps1 $Condition $Task $($Rep + 1)"
Write-Host ""

# Registrar mapeamento
Add-Content (Join-Path $Root "experiment_map.txt") "${Condition}_${Task}_rep${Rep}: $(Split-Path $JsonlPath -Leaf)"
