$dir = Join-Path $HOME ".codex"
$file = Join-Path $dir "config.json"
$backup = Join-Path $dir "config.json.bak"

if (Test-Path $backup) {
    Move-Item $backup $file -Force
    Write-Host "Configuração restaurada."
}
else {
    Write-Host "Nenhum backup encontrado."
}