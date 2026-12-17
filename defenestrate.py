#!/usr/bin/env python3
"""Defenestrate: PowerShell compatibility preflight for skills, plugins, and apps.

Scans a workflow (a skill folder, plugin, MCP config, script, or app manifest)
before it runs on Windows, classifies every incompatibility by how it can be
handled, and emits a verdict plus a remediation plan. The point is that the
check happens BEFORE execution starts, so fixes are applied up front and the
run itself is uninterrupted. Anything that genuinely needs the user (admin,
credentials, destructive steps, security-policy changes) is collected into one
batched ask instead of surfacing one stall at a time mid-flow.

Stdlib only. Runs on Linux/macOS (to audit before shipping to Windows) and on
Windows under `py -3 defenestrate.py ...`.

Exit codes: 0 compatible, 2 compatible-with-shims, 3 needs-rewrite, 4 blocked.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

# fix classes, cheapest first. "stop" means the user must decide.
FIX_ORDER = {"auto": 0, "shim": 1, "install": 2, "rewrite": 3, "stop": 4}

# winget IDs are candidates only. The agent must verify with
# `winget search --id <id> --exact` on the target machine before installing,
# because IDs and versions move. Never install on the strength of this table.
WINGET_CANDIDATES = {
    "git": "Git.Git",
    "node": "OpenJS.NodeJS.LTS",
    "npm": "OpenJS.NodeJS.LTS",
    "npx": "OpenJS.NodeJS.LTS",
    "python": "Python.Python.3.13",
    "jq": "jqlang.jq",
    "rg": "BurntSushi.ripgrep.MSVC",
    "ffmpeg": "Gyan.FFmpeg",
    "gh": "GitHub.cli",
    "pwsh": "Microsoft.PowerShell",
    "docker": "Docker.DockerDesktop",
}
# Optional efficiency/spec tools. Never runtime dependencies: if absent,
# preflight reports them as install findings and execution proceeds.
OPTIONAL_TOOLS = {
    "graphify": "knowledge graph of the codebase; install user-scope with "
                "`uv tool install graphifyy` (PyPI name has a double y) or "
                "`pipx install graphifyy`, then query graphify-out/graph.json "
                "instead of grepping",
    "openspec": "spec-driven development; install user-scope with "
                "`npm install -g @fission-ai/openspec` (Node >= 20.19), "
                "specs live in openspec/specs/, changes in openspec/changes/",
}
KNOWN_TOOLS = sorted(WINGET_CANDIDATES) + sorted(OPTIONAL_TOOLS) + \
    ["curl", "wget", "tar", "ssh", "scp"]


@dataclass
class Finding:
    rule: str
    file: str
    line: int
    severity: str  # info | warn | block
    fix: str  # auto | shim | install | rewrite | stop
    message: str
    remedy: str
    excerpt: str = ""


@dataclass
class Rule:
    rule: str
    pattern: str
    severity: str
    fix: str
    message: str
    remedy: str
    kinds: tuple = ("shell", "md", "json", "other")
    target: str = "any"  # any | 5.1 | 7  (only fires for that target)


RULES = [
    # --- shell scripts that PowerShell cannot run at all ---
    Rule("shebang", r"^#!\s*/(usr/)?bin/(env\s+)?(ba|z)?sh\b", "block", "rewrite",
         "Unix shell script. PowerShell will not execute it.",
         "Rewrite as .ps1, or run under Git Bash/WSL if present and paths allow.",
         kinds=("shell", "other")),
    Rule("sh-invoke", r"\b(bash|sh|zsh)\s+(-c\s+)?[\"']?[\w./-]+\.sh\b|\b(bash|sh)\s+-c\b",
         "block", "rewrite", "Invokes a Unix shell directly.",
         "Replace with the PowerShell equivalent, or route to Git Bash/WSL deliberately."),
    Rule("sh-script-invoke", r"(^|[\s;&|])\./[\w./-]+\.sh\b", "block", "rewrite",
         "Runs a shell script directly. PowerShell cannot execute it and there is no exec bit.",
         "Rewrite as .ps1, or invoke Git Bash/WSL explicitly with translated paths."),
    Rule("sudo", r"(^|\s)sudo\s", "block", "stop",
         "sudo has no PowerShell equivalent; this needs elevation.",
         "Batch into the single preflight ask. Never self-elevate silently."),
    Rule("pkg-mgr", r"\b(apt(-get)?|brew|yum|dnf|pacman)\s+(install|update|upgrade)\b",
         "block", "install", "Unix/macOS package manager.",
         "Map to a verified winget ID (user scope where possible) or scoop/choco if already present."),
    Rule("chmod", r"\bchmod\s+[+0-7]", "warn", "auto",
         "chmod is meaningless on NTFS ACLs.",
         "Drop it. If it guarded a secret, set an ACL with icacls instead."),
    Rule("chown", r"\bchown\s", "warn", "rewrite",
         "chown does not map to Windows ownership.",
         "Use icacls /takeown only if ownership is the actual requirement."),
    Rule("rm-rf", r"\brm\s+-[a-z]*r[a-z]*f?\b|\brm\s+-[a-z]*f[a-z]*r\b", "warn", "rewrite",
         "rm is a PowerShell alias for Remove-Item and -rf is not a valid parameter set.",
         "Remove-Item -Recurse -Force, with the path resolved and checked first."),
    Rule("mkdir-p", r"\bmkdir\s+-p\b", "warn", "auto",
         "mkdir -p: PowerShell's mkdir already creates parents and does not take -p.",
         "New-Item -ItemType Directory -Force, or plain mkdir."),
    Rule("cp-mv-flags", r"\b(cp|mv)\s+-[a-z]+\b", "warn", "rewrite",
         "cp/mv are aliases for Copy-Item/Move-Item; Unix flags do not parse.",
         "Copy-Item -Recurse / Move-Item -Force as appropriate."),
    Rule("touch", r"(^|\s)touch\s+[\w./~-]", "info", "shim",
         "touch does not exist in PowerShell.",
         "Shim: create if missing, else update LastWriteTime."),
    Rule("which", r"(^|\s)which\s+\w", "info", "shim",
         "which does not exist in PowerShell.",
         "Shim over Get-Command, or call Get-Command directly."),
    Rule("export", r"^\s*export\s+\w+=", "warn", "shim",
         "export VAR=value is shell syntax.",
         "Shim parses NAME=value into $env:NAME, or rewrite to $env:NAME = 'value'."),
    Rule("env-prefix", r"^\s*[A-Z_][A-Z0-9_]*=\S+\s+\w", "warn", "rewrite",
         "VAR=value command prefix is shell syntax.",
         "Set $env:VAR first, run, then restore the prior value."),
    Rule("source", r"^\s*(source|\.)\s+[\w./~-]+\.(sh|bash)\b", "block", "rewrite",
         "Sourcing a shell script.",
         "Dot-source a .ps1 equivalent instead; a .sh cannot be sourced into PowerShell."),
    Rule("heredoc", r"<<-?\s*['\"]?[A-Za-z_]\w*['\"]?(\s|$)", "block", "rewrite",
         "Heredoc syntax does not exist in PowerShell.",
         "Use a here-string @'...'@ or write the file with Set-Content -Encoding utf8."),
    Rule("dev-null", r"/dev/null", "warn", "auto",
         "/dev/null does not exist on Windows.",
         "Redirect to $null. Note 2>$null in 5.1 also swallows NativeCommandError noise."),
    Rule("unix-path", r"(?<![\w:])/(usr|etc|var|opt|home|tmp|bin|sbin)/", "warn", "rewrite",
         "Absolute Unix path.",
         "Map to $env:USERPROFILE, $env:TEMP, $env:ProgramFiles, or a path relative to the workflow."),
    Rule("home-tilde", r"(^|[\s\"'=])~/", "info", "auto",
         "~/ works in PowerShell paths but not inside every native tool argument.",
         "Expand to $env:USERPROFILE when passing to native executables."),
    Rule("dollar-home", r"\$HOME\b", "info", "auto",
         "$HOME exists in PowerShell but is read-only and not the same contract as shell.",
         "Prefer $env:USERPROFILE for anything a child process must inherit."),
    Rule("grep-sed-awk", r"\b(grep|sed|awk|xargs)\s+\S", "warn", "rewrite",
         "grep/sed/awk/xargs are not present by default and flag dialects differ where they are.",
         "Select-String, -replace, ForEach-Object; or install ripgrep and use rg."),
    Rule("find-exec", r"\bfind\s+\S+\s+.*-(name|type|exec|mtime)\b", "warn", "rewrite",
         "Unix find semantics.",
         "Get-ChildItem -Recurse -Filter / -Include with Where-Object on LastWriteTime."),
    Rule("ln-s", r"\bln\s+-s\b", "warn", "stop",
         "Symlink creation needs Developer Mode or elevation on Windows.",
         "Check Developer Mode in preflight. Prefer a junction (mklink /J, no elevation) for directories."),
    Rule("macos-clipboard", r"\b(pbcopy|pbpaste)\b", "info", "shim",
         "macOS clipboard tools.",
         "Shim to Set-Clipboard/Get-Clipboard."),
    Rule("macos-app", r"\b(osascript|launchctl|defaults\s+write|open\s+-a)\b",
         "block", "rewrite", "macOS-only tool.",
         "Needs a real Windows equivalent: COM automation, Task Scheduler, or a service."),
    Rule("systemctl", r"\bsystemctl\s", "block", "rewrite",
         "systemd unit control.",
         "Windows service (Get/Set-Service) or a Scheduled Task, depending on intent."),
    Rule("curl-alias", r"\bcurl\s+-[a-zA-Z]", "warn", "auto",
         "In Windows PowerShell 5.1 curl is an alias for Invoke-WebRequest and Unix flags fail. In PowerShell 7 the alias is gone and curl.exe is real.",
         "Call curl.exe explicitly, or Invoke-RestMethod/Invoke-WebRequest."),
    Rule("wget-alias", r"\bwget\s+[-\"']", "warn", "auto",
         "Same alias trap as curl in 5.1.",
         "Invoke-WebRequest -OutFile, or curl.exe -o."),
    Rule("python3", r"\bpython3\b|\bpip3\b", "warn", "shim",
         "python3/pip3 usually do not exist on Windows; the py launcher does. A python3.exe stub may open the Microsoft Store.",
         "Shim python3 to py -3 after verifying `py -3 --version`, or call py -3 directly."),
    Rule("chain-ops", r"&&|\|\|", "block", "rewrite",
         "&& and || are PowerShell 7+ only. Windows PowerShell 5.1 is a parse error.",
         "Target pwsh 7, or rewrite as `cmd; if ($LASTEXITCODE -eq 0) { ... }`.",
         kinds=("shell", "md", "json", "ps"), target="5.1"),
    Rule("docker-pwd", r"docker\s+run\b.*\$\(pwd\)", "warn", "rewrite",
         "$(pwd) volume mounts produce a Windows path Docker may reject or misread.",
         "Resolve the path, convert separators for the engine in use, and quote the -v argument."),
    Rule("crlf-shebang", r"^#!.*\r$", "warn", "auto",
         "CRLF after a shebang breaks the interpreter line under WSL/Git Bash.",
         "Normalize the file to LF if it will ever run under a Unix shell."),
    # --- PowerShell version traps inside .ps1 files ---
    Rule("ps7-syntax", r"\?\?|\?\s*[^:]+:\s*|ForEach-Object\s+-Parallel|\$IsWindows|\$IsLinux|\$IsMacOS",
         "block", "rewrite",
         "PowerShell 7-only syntax/variable in a script that may run under 5.1.",
         "Guard with $PSVersionTable.PSVersion, or declare #Requires -Version 7 and ensure pwsh is installed.",
         kinds=("ps",), target="5.1"),
    Rule("encoding-default", r"\b(Out-File|Set-Content|Add-Content)\b(?![^\n]*-Encoding)",
         "warn", "auto",
         "No -Encoding. 5.1 defaults to UTF-16LE for Out-File and ASCII for Set-Content; 7 defaults to utf8NoBOM. The same script writes different bytes per host.",
         "Always pass -Encoding utf8 (note: 5.1 utf8 writes a BOM, 7 does not).",
         kinds=("ps",)),
    Rule("redirect-encoding", r"[^|]\s>\s*[\w.$\"'\\/-]+\.(json|ya?ml|toml|md|txt|csv)\b",
         "warn", "auto",
         "Redirection encoding differs between 5.1 (UTF-16LE) and 7 (utf8NoBOM). Parsers downstream will choke on one of them.",
         "Pipe to Out-File -Encoding utf8 instead.",
         kinds=("ps",)),
    Rule("exec-policy", r"Set-ExecutionPolicy\b(?![^\n]*-Scope\s+Process)",
         "block", "stop",
         "Changes execution policy beyond this process. That is a security-posture change.",
         "Use -Scope Process for the run only. Anything wider goes in the batched ask."),
    Rule("iex-download", r"\b(iex|Invoke-Expression)\b[^\n]*(DownloadString|Invoke-WebRequest|Invoke-RestMethod|http)",
         "block", "stop",
         "Download-and-execute cradle. Classic supply-chain and AV-flag pattern.",
         "Download to a file, hash it, read it, then run it. Never auto-approve."),
    Rule("native-stderr", r"\b\w+\.exe\b[^\n]*2>&1", "info", "auto",
         "In 5.1, redirecting a native command's stderr wraps lines in NativeCommandError and can flip $? to false on success.",
         "Check $LASTEXITCODE for native commands; do not trust $? after 2>&1 in 5.1.",
         kinds=("ps", "shell", "md")),
    # --- Python portability ---
    Rule("py-unix", r"^\s*(import|from)\s+(fcntl|pwd|grp|termios|resource)\b|os\.fork\(|signal\.SIG(KILL|USR1|USR2|CHLD)",
         "block", "rewrite", "Unix-only Python API.",
         "Guard by sys.platform and provide the Windows path, or keep this step on Linux/WSL.",
         kinds=("py",)),
    Rule("py-shell", r"(os\.system|subprocess\.\w+)\([^\n]*(rm\s+-|chmod|grep|sed|/bin/|bash)",
         "warn", "rewrite", "Python shelling out to Unix commands.",
         "Use pathlib/shutil, or branch on sys.platform with the PowerShell/native equivalent.",
         kinds=("py",)),
]

SHELL_FENCE_LANGS = {"bash", "sh", "zsh", "shell", "console", "terminal", ""}
TEXT_SUFFIXES = {".md", ".txt", ".yaml", ".yml", ".toml", ".json", ".sh", ".bash",
                 ".zsh", ".ps1", ".psm1", ".py", ".js", ".ts", ".cfg", ".ini"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


SECRET_RX = re.compile(
    r"(?i)\b([A-Z0-9_]*(?:TOKEN|SECRET|PASSWORD|PASSWD|API[_-]?KEY|PRIVATE[_-]?KEY|AUTH)[A-Z0-9_]*)"
    r"(\s*[:=]\s*)\S+")


def redact(text: str) -> str:
    return SECRET_RX.sub(r"\1\2<redacted>", text)


def kind_of(path: Path) -> str:
    s = path.suffix.lower()
    if s in {".sh", ".bash", ".zsh"}:
        return "shell"
    if s in {".ps1", ".psm1"}:
        return "ps"
    if s == ".md":
        return "md"
    if s == ".json":
        return "json"
    if s == ".py":
        return "py"
    return "other"


def iter_files(root: Path):
    if root.is_file():
        yield root
        return
    for p in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES:
            yield p


def md_shell_lines(text: str):
    """Yield (lineno, line) for lines inside shell-ish fenced code blocks."""
    in_fence = False
    lang = ""
    for i, line in enumerate(text.splitlines(), 1):
        m = re.match(r"^\s*```(\w*)\s*$", line)
        if m:
            if in_fence:
                in_fence, lang = False, ""
            else:
                in_fence, lang = True, m.group(1).lower()
            continue
        if in_fence and lang in SHELL_FENCE_LANGS:
            yield i, line


def json_findings(path: Path, text: str, target: str):
    """Structural checks a line scan cannot see: MCP servers, npm scripts."""
    out = []
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return out

    def add(rule, sev, fix, msg, remedy, excerpt=""):
        out.append(Finding(rule, str(path), 0, sev, fix, msg, remedy, redact(excerpt)[:120]))

    servers = {}
    if isinstance(data, dict):
        servers = data.get("mcpServers") or data.get("mcp_servers") or {}
        if isinstance(data.get("mcp"), dict):
            servers = servers or data["mcp"].get("servers", {})
    for name, cfg in (servers or {}).items():
        if not isinstance(cfg, dict):
            continue
        cmd = str(cfg.get("command", ""))
        args = [str(a) for a in cfg.get("args", [])]
        if cmd in {"npx", "npm", "yarn", "pnpm"}:
            add("mcp-npx", "block", "rewrite",
                f"MCP server '{name}' launches via {cmd}. On Windows that resolves to a .cmd shim, which many MCP hosts fail to spawn directly (ENOENT / EINVAL).",
                "Wrap it: command 'cmd', args ['/c', 'npx', ...]. Verify against the host in use.",
                f"{cmd} {' '.join(args)}")
        if cmd in {"python3", "pip3"}:
            add("mcp-python3", "warn", "shim",
                f"MCP server '{name}' uses {cmd}, which usually does not exist on Windows.",
                "Use 'py' with args ['-3', ...], or the venv's python.exe by absolute path.", cmd)
        if cmd.startswith("/") or cmd.startswith("~/"):
            add("mcp-unix-path", "block", "rewrite",
                f"MCP server '{name}' command is a Unix path.",
                "Absolute Windows path to the .exe, with backslashes escaped in JSON.", cmd)
        for a in args:
            if re.match(r"^/(usr|home|opt|etc)/", a):
                add("mcp-unix-arg", "warn", "rewrite",
                    f"MCP server '{name}' argument is a Unix path.",
                    "Map to a Windows path the server process can open.", a)
    scripts = data.get("scripts") if isinstance(data, dict) else None
    if isinstance(scripts, dict):
        for name, cmd in scripts.items():
            if re.search(r"\b(rm\s+-rf|cp\s+-r|mkdir\s+-p|chmod|export\s+\w+=|&&|\|\||\$\(\w)", str(cmd)):
                add("npm-script-shell", "warn", "rewrite",
                    f"npm script '{name}' assumes a Unix shell. npm on Windows runs scripts under cmd.exe by default.",
                    "Use cross-env / rimraf / shx, set script-shell to pwsh, or rewrite the script in Node.",
                    str(cmd))
    return out


def scan(root: Path, target: str):
    findings: list[Finding] = []
    tools_seen: set[str] = set()
    files = list(iter_files(root))
    for path in files:
        kind = kind_of(path)
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        text = raw.decode("utf-8", errors="replace")
        if kind == "json":
            findings.extend(json_findings(path, text, target))
        if kind == "json":
            lines, scan_kind = [], "json"
        elif kind == "md":
            lines = list(md_shell_lines(text))
            scan_kind = "shell"
        else:
            lines = list(enumerate(text.splitlines(), 1))
            scan_kind = kind
        for rule in RULES:
            if rule.target != "any" and rule.target != target:
                continue
            if scan_kind not in rule.kinds and kind not in rule.kinds:
                continue
            rx = re.compile(rule.pattern)
            for lineno, line in lines:
                if rx.search(line):
                    findings.append(Finding(rule.rule, str(path), lineno, rule.severity,
                                            rule.fix, rule.message, rule.remedy,
                                            redact(line.strip())[:120]))
        for tool in KNOWN_TOOLS:
            if re.search(rf"(^|[\s\"'(\[|;&]){re.escape(tool)}(\s|$|[\"')\]])", text, re.M):
                tools_seen.add(tool)
    # one finding per rule per file keeps the plan readable; keep first line hit
    seen, deduped = set(), []
    for f in findings:
        key = (f.rule, f.file)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(f)
    deduped.sort(key=lambda f: (-FIX_ORDER[f.fix], f.file, f.line))
    return deduped, sorted(tools_seen), len(files)


def verdict(findings):
    if not findings:
        return "COMPATIBLE", 0
    worst = max(FIX_ORDER[f.fix] for f in findings)
    return {0: ("COMPATIBLE", 0), 1: ("COMPATIBLE-WITH-SHIMS", 2),
            2: ("COMPATIBLE-WITH-SHIMS", 2), 3: ("NEEDS-REWRITE", 3),
            4: ("BLOCKED", 4)}[worst]


SHIM_SNIPPETS = {
    "touch": "function touch { param([Parameter(ValueFromRemainingArguments)][string[]]$Path)\n"
             "  foreach ($p in $Path) { if (Test-Path $p) { (Get-Item $p).LastWriteTime = Get-Date }\n"
             "    else { New-Item -ItemType File -Path $p | Out-Null } } }",
    "which": "function which { param([string]$Name) (Get-Command $Name -ErrorAction SilentlyContinue).Source }",
    "export": "function export { param([Parameter(ValueFromRemainingArguments)][string[]]$Pair)\n"
              "  foreach ($p in $Pair) { if ($p -match '^([^=]+)=(.*)$') {\n"
              "    Set-Item -Path \"env:$($Matches[1])\" -Value $Matches[2] } } }",
    "python3": "function python3 { py -3 @args }\nfunction pip3 { py -3 -m pip @args }",
    "macos-clipboard": "function pbcopy { $input | Set-Clipboard }\nfunction pbpaste { Get-Clipboard }",
}


def render_shims(findings):
    needed = []
    for f in findings:
        if f.fix == "shim" and f.rule in SHIM_SNIPPETS and f.rule not in needed:
            needed.append(f.rule)
    header = ("# Generated by Defenestrate. Dot-source before running the workflow:\n"
              "#   . .\\Defenestrate.Shims.ps1\n"
              "# Shims are additive only. Nothing here shadows rm/cp/mv/ls/cat, whose\n"
              "# PowerShell aliases take different parameters and must be rewritten, not shimmed.\n")
    if not needed:
        return header + "# No shims required for this workflow.\n"
    return header + "\n" + "\n\n".join(SHIM_SNIPPETS[n] for n in needed) + "\n"


def render_plan(root, target, findings, tools, n_files, verdict_name):
    lines = [f"# Defenestrate preflight: {root}", "",
             f"- Target: Windows PowerShell {target}" if target == "5.1"
             else "- Target: PowerShell 7 (pwsh)",
             f"- Files scanned: {n_files}",
             f"- Verdict: **{verdict_name}**",
             f"- Tools referenced: {', '.join(tools) if tools else 'none detected'}", ""]
    if tools:
        lines += ["## Tool availability (verify on the target machine)", ""]
        for t in tools:
            wid = WINGET_CANDIDATES.get(t)
            if wid:
                lines.append(f"- `{t}`: candidate winget ID `{wid}`, verify with "
                             f"`winget search --id {wid} --exact` before installing.")
            elif t in OPTIONAL_TOOLS:
                lines.append(f"- `{t}` (optional): {OPTIONAL_TOOLS[t]}.")
            else:
                lines.append(f"- `{t}`: ships with Windows, check it is the real .exe and not an alias.")
        lines.append("")
    # Efficiency/spec context already in the project, if any.
    root_path = Path(root)
    context = []
    if (root_path / "graphify-out" / "graph.json").is_file():
        context.append("- Graphify graph present (`graphify-out/graph.json`): query it "
                       "(`graphify explain/path/query`) before grepping; refresh with "
                       "`graphify update .` if sources changed since it was built.")
    if (root_path / "openspec" / "specs").is_dir():
        context.append("- OpenSpec present (`openspec/specs/` is the source of truth): "
                       "read specs before changing behavior; record changes as "
                       "proposals under `openspec/changes/`, never edit specs directly.")
    if context:
        lines += ["## Efficiency and spec tracking", ""] + context + [""]
    stops = [f for f in findings if f.fix == "stop"]
    if stops:
        lines += ["## The one batched ask (everything that needs the user)", ""]
        for f in stops:
            loc = f"{f.file}:{f.line}" if f.line else f.file
            lines.append(f"- [{f.rule}] {loc} - {f.message} {f.remedy}")
        lines.append("")
    rest = [f for f in findings if f.fix != "stop"]
    if rest:
        lines += ["## Handled before the run starts (no interruption)", ""]
        for f in rest:
            loc = f"{f.file}:{f.line}" if f.line else f.file
            lines.append(f"- [{f.fix}] [{f.rule}] {loc} - {f.message}")
            lines.append(f"  Fix: {f.remedy}")
            if f.excerpt:
                lines.append(f"  Seen: `{f.excerpt}`")
        lines.append("")
    if not findings:
        lines += ["No incompatibilities found. Run it.", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Defenestrate PowerShell compatibility preflight")
    ap.add_argument("path", help="Skill/plugin/app folder, or a single file")
    ap.add_argument("--target", choices=["5.1", "7"], default="5.1",
                    help="PowerShell to target. Default 5.1, the one Windows ships.")
    ap.add_argument("--json", action="store_true", help="Emit JSON instead of a plan")
    ap.add_argument("--plan-out", help="Write the markdown plan here")
    ap.add_argument("--shim-out", help="Write generated PowerShell shims here")
    args = ap.parse_args(argv)

    root = Path(args.path)
    if not root.exists():
        print(f"defenestrate: no such path: {root}", file=sys.stderr)
        return 4
    findings, tools, n_files = scan(root, args.target)
    name, code = verdict(findings)
    if args.shim_out:
        Path(args.shim_out).write_text(render_shims(findings), encoding="utf-8")
    plan = render_plan(root, args.target, findings, tools, n_files, name)
    if args.plan_out:
        Path(args.plan_out).write_text(plan, encoding="utf-8")
    if args.json:
        print(json.dumps({"verdict": name, "exit_code": code, "target": args.target,
                          "files_scanned": n_files, "tools": tools,
                          "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(plan)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
