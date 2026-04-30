$dir = Join-Path $HOME ".codex"
$file = Join-Path $dir "config.json"
$backup = Join-Path $dir "config.json.bak"

New-Item -ItemType Directory -Force -Path $dir | Out-Null

if (Test-Path $file) {
    Copy-Item $file $backup -Force
    Write-Host "Backup criado em $backup"
}

@"
{
  "profiles": {
    "experiment": {
      "sandbox": "workspace-write",
      "approval_policy": "never"
    }
  },
  "active_profile": "experiment"
}
"@ | Set-Content $file -Encoding UTF8

Write-Host "Configuração isolada aplicada."