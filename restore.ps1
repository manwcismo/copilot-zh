# 一键回滚 GitHub Copilot 桌面版汉化
$ErrorActionPreference = 'Stop'
$dir = Join-Path $env:LOCALAPPDATA 'Programs\GitHub Copilot'
$bk  = Join-Path $PSScriptRoot 'backup\github.exe.orig'
if (-not (Test-Path -LiteralPath $bk)) { throw "找不到备份: $bk（先运行 python pipeline.py install 会自动生成）" }
Get-Process | Where-Object { $_.ProcessName -like 'github*' } | Stop-Process -Force
Start-Sleep -Seconds 4
Copy-Item -LiteralPath $bk -Destination (Join-Path $dir 'github.exe') -Force
'已还原原版 github.exe'
Start-Process -FilePath (Join-Path $dir 'github.exe')