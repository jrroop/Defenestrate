# PowerShell compatibility matrix

What breaks when a skill, plugin, or app written for bash/zsh lands on
Windows, and what Defenestrate does about it. Target is Windows PowerShell
5.1 unless pwsh 7 is verified present and actually used to launch.

## Fix classes

- auto: mechanical, reversible, applied silently before the run.
- shim: an additive function from Defenestrate.Shims.ps1 covers it.
- install: a missing tool, installed user-scope after verifying the ID.
- rewrite: the step is translated to native PowerShell or the Windows
  equivalent, original left untouched.
- stop: the user decides. Batched into one preflight ask.

## Shell syntax

| Written for Unix | On PowerShell | Class | Fix |
|---|---|---|---|
| `#!/bin/bash`, `./setup.sh` | Will not execute, no exec bit | rewrite | Translate to .ps1, or Git Bash/WSL deliberately |
| `cmd1 && cmd2`, `cmd1 \|\| cmd2` | Parse error in 5.1, fine in 7 | rewrite | Target pwsh 7, or `cmd1; if ($LASTEXITCODE -eq 0) { cmd2 }` |
| `export VAR=value` | Parse error | shim | `export` shim, or `$env:VAR = 'value'` |
| `VAR=value cmd` | Parse error | rewrite | Set `$env:VAR`, run, restore |
| `source x.sh`, `. x.sh` | Cannot source shell into PowerShell | rewrite | Dot-source a .ps1 equivalent |
| `cat <<EOF > file` | No heredocs | rewrite | Here-string `@'...'@` or Set-Content -Encoding utf8 |
| `$(cmd)` | Works, different quoting | auto | Verify argument quoting at the call site |
| `` `cmd` `` backticks | Backtick is the escape character | rewrite | `$(cmd)` |
| `2>/dev/null` | No such path | auto | `2>$null`, and check $LASTEXITCODE not $? in 5.1 |
| `~/data`, `$HOME/data` | ~ works in PowerShell, not in every native arg | auto | Expand to $env:USERPROFILE for native tools |
| `/tmp/x`, `/usr/local/bin`, `/etc/...` | No such paths | rewrite | $env:TEMP, $env:ProgramFiles, workflow-relative |

## Commands

| Unix | PowerShell reality | Class | Fix |
|---|---|---|---|
| `rm -rf dir` | rm aliases Remove-Item, -rf invalid | rewrite | Remove-Item -Recurse -Force, path resolved and printed first |
| `cp -r`, `mv -f` | Aliases, Unix flags invalid | rewrite | Copy-Item -Recurse, Move-Item -Force |
| `mkdir -p` | mkdir exists, -p invalid, parents already created | auto | New-Item -ItemType Directory -Force |
| `touch file` | Does not exist | shim | Create or bump LastWriteTime |
| `which tool` | Does not exist | shim | Get-Command |
| `chmod +x` | Meaningless on NTFS | auto | Drop it; icacls if it guarded a secret |
| `ln -s a b` | Needs Developer Mode or elevation | stop | Junction `mklink /J` for directories needs neither |
| `grep`, `sed -i`, `awk`, `xargs` | Absent by default | rewrite | Select-String, -replace, ForEach-Object, or install ripgrep |
| `find . -name '*.log' -mtime +7` | Different tool entirely | rewrite | Get-ChildItem -Recurse with Where-Object |
| `curl -s url -o file` | 5.1 curl is Invoke-WebRequest alias, flags fail; 7 has real curl.exe | auto | Call curl.exe explicitly |
| `wget url` | Same alias trap | auto | Invoke-WebRequest -OutFile or curl.exe -O |
| `python3`, `pip3` | Usually absent; Store stub may open the Store | shim | py -3 launcher, verified first |
| `sudo cmd` | No equivalent | stop | Batched elevation ask, never silent |
| `apt/brew/yum install` | Wrong OS | install | Verified winget ID, user scope where possible |
| `pbcopy` / `pbpaste` | macOS only | shim | Set-Clipboard / Get-Clipboard |
| `osascript`, `launchctl`, `defaults write` | macOS only | rewrite | COM, Task Scheduler, registry via Set-ItemProperty |
| `systemctl restart x` | No systemd | rewrite | Restart-Service, or a Scheduled Task |
| `open file` | macOS only | shim | Start-Process |
| `tar -xzf` | bsdtar ships with Windows 10+ | auto | tar.exe works; check path separators in the archive |

## Plugins and MCP servers

| Pattern | Failure on Windows | Class | Fix |
|---|---|---|---|
| MCP `command: "npx"` | Resolves to npx.cmd; many hosts fail to spawn .cmd directly | rewrite | `command: "cmd"`, args `["/c", "npx", ...]` |
| MCP `command: "python3"` | Not found, or Store stub | shim | `py` with `-3`, or venv python.exe absolute path |
| MCP args with `/Users/...`, `/opt/...` | Server opens a path that does not exist | rewrite | Windows absolute path, backslashes escaped in JSON |
| npm scripts with `rm -rf`, `&&`, `export` | npm runs scripts under cmd.exe by default | rewrite | cross-env/rimraf/shx, script-shell pwsh, or Node script |
| Plugin manifest requiring `bash`/`jq`/`rg` bins | Bin absent | install | Verified winget ID before first run, not at failure time |
| Skill instructions in bash fences | Agent copies them verbatim into PowerShell | rewrite | Preflight translates the fences; agent runs the translation |

## PowerShell version traps (5.1 vs 7)

| Feature | 5.1 | 7 |
|---|---|---|
| `&&`, `\|\|`, ternary, `??` | Parse error | Works |
| `$IsWindows` / `$IsLinux` | Does not exist | Works |
| `ForEach-Object -Parallel` | Does not exist | Works |
| `Out-File` default encoding | UTF-16LE | utf8NoBOM |
| `Set-Content` default encoding | ASCII | utf8NoBOM |
| `>` redirection | UTF-16LE | utf8NoBOM |
| `-Encoding utf8` | Writes a BOM | No BOM |
| `curl` / `wget` | Invoke-WebRequest aliases | Aliases removed, real curl.exe |
| Native stderr with `2>&1` | Wraps in NativeCommandError, $? can flip false on success | Cleaner, still check $LASTEXITCODE |

Rule that falls out of the table: always pass `-Encoding utf8`, always call
`curl.exe`, always check `$LASTEXITCODE`, and declare `#Requires -Version`
in any script that uses 7-only syntax.

## Security lines that never move for flow

- Execution policy: `-Scope Process` only. Wider is a stop item.
- No download-and-execute (`iex (DownloadString ...)`) ever. Download, hash,
  read, then run.
- No self-elevation, no Defender/SmartScreen changes, no credential use
  beyond the task that asked for it.
- Recursive deletes resolve and print the path first and stay inside the
  workflow tree.
