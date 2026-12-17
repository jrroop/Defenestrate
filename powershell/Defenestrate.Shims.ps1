# Defenestrate shims: additive Unix-isms for Windows PowerShell 5.1 and 7.
# Dot-source before running a workflow that was written for bash/zsh:
#   . .\Defenestrate.Shims.ps1
#
# Deliberately NOT shimmed: rm, cp, mv, ls, cat, mkdir. Those names already
# exist in PowerShell as aliases for cmdlets whose parameters differ from the
# Unix flags (-rf, -p, -la). Shadowing them would make scripts appear to work
# while doing something subtly different. Defenestrate rewrites those calls
# instead. Everything below only adds names PowerShell does not have, or
# replaces a name that is broken by default (python3 Store stub, curl alias
# is handled by calling curl.exe, not by shimming curl).

function touch {
    param([Parameter(ValueFromRemainingArguments)][string[]]$Path)
    foreach ($p in $Path) {
        if (Test-Path -LiteralPath $p) {
            (Get-Item -LiteralPath $p).LastWriteTime = Get-Date
        } else {
            New-Item -ItemType File -Path $p | Out-Null
        }
    }
}

function which {
    param([Parameter(Mandatory)][string]$Name)
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($cmd) { $cmd.Source } else { $null }
}

function export {
    param([Parameter(ValueFromRemainingArguments)][string[]]$Pair)
    foreach ($p in $Pair) {
        if ($p -match '^([^=]+)=(.*)$') {
            Set-Item -Path "env:$($Matches[1])" -Value $Matches[2]
        } else {
            Write-Warning "export: ignoring '$p', expected NAME=value"
        }
    }
}

# Only define python3/pip3 when they do not already resolve to a real
# interpreter. On many Windows installs python3.exe is a Microsoft Store
# stub that opens the Store instead of running code.
$script:DefenestratePy = Get-Command py -ErrorAction SilentlyContinue
if ($script:DefenestratePy) {
    $python3Cmd = Get-Command python3 -ErrorAction SilentlyContinue
    $isStoreStub = $python3Cmd -and $python3Cmd.Source -like '*\WindowsApps\*'
    if (-not $python3Cmd -or $isStoreStub) {
        function python3 { py -3 @args }
        function pip3 { py -3 -m pip @args }
    }
}

function pbcopy { $input | Set-Clipboard }
function pbpaste { Get-Clipboard }

function open {
    param([Parameter(ValueFromRemainingArguments)][string[]]$Target)
    foreach ($t in $Target) { Start-Process $t }
}

# Write UTF-8 the same way on 5.1 and 7. Note 5.1 -Encoding utf8 emits a BOM
# and 7 does not; consumers that care should strip a leading BOM.
function Set-ContentUtf8 {
    param(
        [Parameter(Mandatory)][string]$Path,
        [Parameter(ValueFromPipeline)][string]$Value
    )
    begin { $lines = [System.Collections.Generic.List[string]]::new() }
    process { $lines.Add($Value) }
    end { $lines | Out-File -FilePath $Path -Encoding utf8 }
}

# Convert a Unix path from a skill/plugin config into a Windows path.
# Handles ~, $HOME, /tmp, and forward slashes. Anything else absolute and
# Unix-rooted is returned unchanged so the caller can flag it, not guess.
function ConvertFrom-UnixPath {
    param([Parameter(Mandatory)][string]$Path)
    $p = $Path
    if ($p -eq '~' -or $p.StartsWith('~/')) {
        $p = Join-Path $env:USERPROFILE $p.Substring(2)
    } elseif ($p.StartsWith('$HOME/')) {
        $p = Join-Path $env:USERPROFILE $p.Substring(6)
    } elseif ($p -eq '/tmp' -or $p.StartsWith('/tmp/')) {
        $p = Join-Path $env:TEMP $p.Substring(5)
    }
    if ($p -match '^[A-Za-z]:' -or $p.StartsWith('\\')) {
        return $p -replace '/', '\'
    }
    return $p
}
