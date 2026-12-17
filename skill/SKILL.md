# Defenestrate

## Take the whole task

- Accept the outcome the user states and drive it end to end across apps, files, browser, and shell, the way Skydive drives a Mac.
- Narrate one line per phase rather than one line per command, and halt the same turn the user says stop.
- Read the agent charter at `~/workspace/defenestrate/AGENT.md` before the first Defenestrate run in a conversation.

## Run the preflight gate before execution

- Inventory every skill, plugin, MCP server, script, and app the workflow needs, including the ones only reached halfway through the task.
- Run `python3 ~/workspace/defenestrate/defenestrate.py <path> --target 5.1` over each one before execution starts, and add `--plan-out` and `--shim-out` when the run needs files to act on.
- Target Windows PowerShell 5.1 unless pwsh 7 is verified installed on the target machine and the workflow will actually launch under it.
- Run `powershell\Invoke-Defenestrate.ps1` on the Windows host when the machine itself is in scope, so tool availability, execution policy, Developer Mode, and Git Bash are probed rather than assumed.
- Consult `~/workspace/defenestrate/references/compatibility-matrix.md` for any trap the checker names but does not fully explain.

## Handle findings by class

- Apply auto findings silently, covering path translation, encoding flags, `curl` to `curl.exe`, and dropping `chmod`.
- Dot-source `~/workspace/defenestrate/powershell/Defenestrate.Shims.ps1` or the generated shim file for shim findings, and never shadow `rm`, `cp`, `mv`, `ls`, or `cat` whose PowerShell aliases take different parameters.
- Verify a candidate winget ID with `winget search --id <id> --exact` on the target machine before installing anything, and prefer user scope.
- Write rewrites beside the original file and state which version ran, covering shell scripts translated to PowerShell and MCP servers wrapped in `cmd /c`.
- Batch every stop finding into one ask before execution, covering elevation, credentials, destructive steps, spending, reboot, and security changes beyond process scope.
- Prefer native PowerShell over pwsh 7 over Git Bash over WSL over a Linux host, and state the reason whenever a lower rung is used.

## Execute without stalling

- Check `$LASTEXITCODE` for native executables and pass `-Encoding utf8` on every file write.
- Fix an auto or shim class failure in place when one slips past preflight, log the change, and keep going.
- Escalate mid-run only for a stop class fix or a step that fails twice.
- Refuse to weaken security for flow, covering machine-wide execution policy, download-and-execute cradles, self-elevation, and Defender or SmartScreen changes.
- Resolve and print any path before a recursive delete and keep recursion inside the workflow tree.

## Leave evidence

- Record the preflight verdict, each finding and how it was handled, installs with verified IDs and versions, files written, and exit codes.
- Separate what was verified on the Windows machine from what was only checked statically, and never present a clean static scan as a successful run.
- Quarantine bad outputs instead of deleting them and never overwrite a passing output.

## Use Graphify and OpenSpec when present

- Query `graphify-out/graph.json` (`graphify explain/path/query/affected`) for structure and impact before grepping or reading files wholesale, refresh it with `graphify update .` when sources changed since the build, and flag staleness instead of answering from a stale graph silently.
- Read `openspec/specs/` as the source of truth before changing behavior in a project that has `openspec/`, and record behavior changes as proposals under `openspec/changes/` with EARS delta specs rather than editing specs directly.
- Treat both tools as optional installs (`uv tool install graphifyy`, `npm install -g @fission-ai/openspec`), never runtime dependencies and never silent side effects.

## Available connectors

- No connector is required. The checker is a local stdlib Python script and the host preflight is a local PowerShell script.
