$ErrorActionPreference = "Stop"

Write-Host "======================================"
Write-Host " Verificação de Ambiente"
Write-Host "======================================"

$fail = $false

function Test-Cmd($cmd, $label) {
    if (Get-Command $cmd -ErrorAction SilentlyContinue) {
        Write-Host "[OK] $label"
    }
    else {
        Write-Host "[ERRO] $label não encontrado"
        $script:fail = $true
    }
}

Test-Cmd git "Git"
Test-Cmd python "Python"
Test-Cmd pip "pip"
Test-Cmd node "Node.js"
Test-Cmd npm "npm"
Test-Cmd pytest "pytest"

if (Get-Command codex -ErrorAction SilentlyContinue) {
    Write-Host "[OK] Codex CLI"
}
else {
    Write-Host "[AVISO] Codex CLI não encontrado"
}

if (Test-Path ".\CODEX.md") {
    Write-Host "[OK] CODEX.md"
}

if ($fail) {
    Write-Host "Ambiente incompleto."
    exit 1
}

Write-Host "Ambiente validado com sucesso."