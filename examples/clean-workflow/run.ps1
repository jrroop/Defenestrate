#Requires -Version 5.1
$ErrorActionPreference = 'Stop'
$out = Join-Path $env:USERPROFILE 'data\cache'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$report = @{ ok = $true; when = (Get-Date).ToString('o') } | ConvertTo-Json
$report | Out-File -FilePath (Join-Path $out 'report.json') -Encoding utf8
curl.exe -s http://localhost:8080/health
if ($LASTEXITCODE -ne 0) { throw "health check failed: $LASTEXITCODE" }
