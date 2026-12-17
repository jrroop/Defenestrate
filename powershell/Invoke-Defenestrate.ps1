<# Invoke-Defenestrate.ps1: host preflight + workflow check on the Windows box.
   Run BEFORE the workflow starts. Probes the machine once, runs the static
   checker, and writes an evidence JSON. Exit codes match defenestrate.py:
   0 compatible, 2 compatible-with-shims, 3 needs-rewrite, 4 blocked.

   This script only reads. It installs nothing, elevates nothing, and changes
   no policy. Fixes are applied by the agent from the plan it produces, so
   every change stays attributable and reversible.

   Live-tested on Windows 11 on Dec 17, 2026 under Windows PowerShell 5.1.26100:
   both example verdicts and exit codes correct, no script errors. That run
   had Process=Bypass in effect, so launching under the machine default
   policy is untested. Where policy blocks -File, launch process-scoped:
     powershell -ExecutionPolicy Bypass -File .\Invoke-Defenestrate.ps1 ...
   That changes nothing beyond the one process.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Path,
    [ValidateSet('5.1', '7')][string]$Target = '5.1',
    [string]$EvidencePath = (Join-Path $PWD 'defenestrate-evidence.json')
)
$ErrorActionPreference = 'Stop'

function Test-Tool([string]$Name) {
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if (-not $cmd) { return @{ present = $false } }
    # ffmpeg takes -version, and wsl --version emits UTF-16LE, so strip NULs.
    $versionArg = if ($Name -eq 'ffmpeg') { '-version' } else { '--version' }
    $version = $null
    try {
        $version = (& $Name $versionArg 2>$null | Select-Object -First 1)
        $version = ("$version" -replace "`0", '').Trim()
    } catch { $version = $null }
    return @{ present = $true; source = $cmd.Source; version = "$version" }
}

$isAdmin = ([Security.Principal.WindowsPrincipal] `
    [Security.Principal.WindowsIdentity]::GetCurrent()
    ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

$devMode = $false
try {
    $devMode = (Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock' `
        -Name AllowDevelopmentWithoutDevLicense -ErrorAction Stop
        ).AllowDevelopmentWithoutDevLicense -eq 1
} catch { $devMode = $false }

$longPaths = $false
try {
    $longPaths = (Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' `
        -Name LongPathsEnabled -ErrorAction Stop).LongPathsEnabled -eq 1
} catch { $longPaths = $false }

$tools = @{}
foreach ($t in 'pwsh', 'winget', 'git', 'py', 'python', 'node', 'npm', 'npx',
               'jq', 'rg', 'ffmpeg', 'gh', 'curl.exe', 'tar.exe', 'wsl', 'docker') {
    $tools[$t] = Test-Tool $t
}
# Git Bash is the cheapest Unix-shell fallback when it is already installed.
$gitBash = @("$env:ProgramFiles\Git\bin\bash.exe",
             "${env:ProgramFiles(x86)}\Git\bin\bash.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1

$host_ = [ordered]@{
    psVersion       = $PSVersionTable.PSVersion.ToString()
    psEdition       = $PSVersionTable.PSEdition
    executionPolicy = (Get-ExecutionPolicy -List |
        ForEach-Object { "$($_.Scope)=$($_.ExecutionPolicy)" }) -join '; '
    isAdmin         = $isAdmin
    developerMode   = $devMode
    longPaths       = $longPaths
    gitBash         = $gitBash
    tools           = $tools
}

# Static check. Prefer the py launcher; fall back to python.
$checker = Join-Path (Split-Path $PSScriptRoot -Parent) 'defenestrate.py'
$pyCmd = if (Get-Command py -ErrorAction SilentlyContinue) { @('py', '-3') }
         elseif (Get-Command python -ErrorAction SilentlyContinue) { @('python') }
         else { $null }

$check = $null
$exitCode = 4
if ($pyCmd -and (Test-Path $checker)) {
    if ($pyCmd.Count -gt 1) {
        $json = & $pyCmd[0] $pyCmd[1] $checker $Path --target $Target --json
    } else {
        $json = & $pyCmd[0] $checker $Path --target $Target --json
    }
    $exitCode = $LASTEXITCODE
    $check = ($json -join "`n") | ConvertFrom-Json
} else {
    Write-Warning 'Python or defenestrate.py not found; host probe only, workflow unchecked.'
}

[ordered]@{
    tool      = 'defenestrate'
    when      = (Get-Date).ToString('o')
    path      = (Resolve-Path $Path).Path
    target    = $Target
    host      = $host_
    check     = $check
    exitCode  = $exitCode
} | ConvertTo-Json -Depth 8 | Out-File -FilePath $EvidencePath -Encoding utf8

Write-Host "Defenestrate evidence: $EvidencePath"
if ($check) { Write-Host "Verdict: $($check.verdict)" }
exit $exitCode
