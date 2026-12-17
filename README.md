# Defenestrate

A Windows-native, Skydive-style agent with a PowerShell compatibility gate.
Skydive (OpenAI, Dec 2026) lets you state a whole task and watch ChatGPT
drive a Mac by voice. It is macOS-only, with Windows planned. Defenestrate
is the same shape of agent for a Windows box, built around the problem
Skydive does not have: most skills, plugins, and MCP servers were written
for bash/zsh, and they fail on PowerShell one stall at a time, mid-flow.

Defenestrate checks everything a workflow needs before execution starts,
fixes what is mechanically fixable, shims what is shim-able, installs what
is missing after verifying the package ID, rewrites what needs translating,
and batches everything that genuinely needs the user (elevation,
credentials, destructive steps, security changes) into one ask up front.
Then it runs uninterrupted.

## Pieces

- `AGENT.md` is the agent charter. Drop it into any agent that can drive
  the Windows machine (Muse, Codex, or any agent with shell access) as its system prompt or
  standing instructions.
- `defenestrate.py` is the static compatibility checker. Stdlib only, runs
  anywhere, including before a skill ever reaches the Windows box.
  `py -3 defenestrate.py <skill-or-plugin-path> --target 5.1`
  Exit codes: 0 compatible, 2 compatible-with-shims, 3 needs-rewrite,
  4 blocked. `--json`, `--plan-out`, and `--shim-out` for machine use.
- `powershell/Invoke-Defenestrate.ps1` is the on-host preflight: probes
  PowerShell version, execution policy, admin, Developer Mode, long paths,
  Git Bash, and tool availability, runs the checker, writes evidence JSON.
  Read-only. It installs and changes nothing.
- `powershell/Defenestrate.Shims.ps1` is the additive shim library
  (touch, which, export, python3, pbcopy/pbpaste, open, path conversion).
  It deliberately does not shadow rm/cp/mv/ls/cat.
- `references/compatibility-matrix.md` is the full trap table, including
  the PowerShell 5.1 vs 7 differences.
- `examples/incompatible-skill/` is a deliberately Mac-written skill with
  an MCP config. Preflight verdict: BLOCKED, with the two stop items
  batched and the other 24 findings handled before the run.
- `examples/clean-workflow/` is a 5.1-clean workflow. Verdict: COMPATIBLE.
- `tests/` covers the checker.
- `openspec/` is spec tracking (OpenSpec, schema: spec-driven):
  `openspec/specs/` is the source of truth for behavior, written in EARS
  form; `openspec/changes/` holds reviewable change proposals with delta
  specs. Install the CLI with `npm install -g @fission-ai/openspec`
  (Node >= 20.19); `openspec validate --all` checks the specs.
- `graphify-out/` is a Graphify knowledge graph of this repo
  (`graph.json`, `GRAPH_REPORT.md`, `graph.html`): query it instead of
  grepping (`graphify explain "defenestrate.py"`). Refresh after code
  changes with `graphify update .`. Install with
  `uv tool install graphifyy` (PyPI name has a double y) or
  `pipx install graphifyy`. Code parsing is local; no LLM, no uploads.
- Neither tool is a runtime dependency. The checker reports both as
  optional installs and preflight proceeds without them.

## Status, honestly

Built Dec 17, 2026, deployed to a Windows 11 PC the same day and live-tested
there: 6/6 checker tests pass, both example verdicts and exit codes
correct, shims work in Windows PowerShell 5.1.26100, no .ps1 errors. One
caveat from that run: her shell had Process=Bypass in effect, so launching
under the machine default execution policy is untested. Where policy blocks
-File, launch process-scoped with `powershell -ExecutionPolicy Bypass -File
...`, which changes nothing beyond the one process. Winget IDs in the
checker are candidates to verify on the target machine with
`winget search --id <id> --exact`, never install authority.

## How a run goes

1. User states the task, Skydive-style, whole outcome not steps.
2. Defenestrate inventories the skills, plugins, MCP servers, and apps the
   task needs and runs preflight over all of them.
3. Auto, shim, install, and rewrite findings are handled before execution.
   Stop findings become one batched ask.
4. Execution runs uninterrupted, native PowerShell first, Git Bash and WSL
   only as deliberate fallbacks with the reason stated.
5. The run leaves evidence: verdict, findings and their handling, installs
   with verified IDs, files written, exit codes, and what was verified on
   the machine versus only checked statically.
