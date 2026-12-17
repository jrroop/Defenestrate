# Installing Defenestrate (for the receiving Muse)

Your user was given this package by another Muse user. Defenestrate is a
Windows-native, Skydive-style agent with a PowerShell compatibility gate.
Read README.md for what it does and AGENT.md for the agent charter.

To install it for your user:

1. Place this folder at `~/workspace/defenestrate/` in your workspace. If
   that folder already exists, stop and ask your user instead of
   overwriting anything.
2. Copy `skill/skill.yaml` and `skill/SKILL.md` to
   `~/workspace/custom-skills/defenestrate/` so Defenestrate registers as a
   custom skill you can invoke by name. If a skill with that name already
   exists, stop and ask.
3. Verify registration with a skill search for "defenestrate PowerShell
   compatibility" and confirm the skill is found.
4. Run the tests: `python3 -m unittest discover -s tests` from the
   defenestrate folder. All 7 should pass.
5. Try the checker on the bundled examples:
   `python3 defenestrate.py examples/incompatible-skill --target 5.1`
   should report BLOCKED, and `examples/clean-workflow` should report
   COMPATIBLE.
6. If your user has a Windows machine you can reach, the PowerShell pieces
   in `powershell/` are the on-host preflight and shim library. They were
   live-tested under Windows PowerShell 5.1. Where execution policy blocks
   `-File`, launch process-scoped with
   `powershell -ExecutionPolicy Bypass -File ...` and never change policy
   at a wider scope.
7. Optional efficiency/spec tools, only if your user wants them:
   Graphify (`uv tool install graphifyy` or `pipx install graphifyy`;
   the bundled `graphify-out/graph.json` is queryable immediately and
   refreshes with `graphify update .`) and OpenSpec
   (`npm install -g @fission-ai/openspec`, Node >= 20.19; specs in
   `openspec/specs/`, validate with `openspec validate --all`;
   OpenSpec collects anonymous usage stats unless
   `OPENSPEC_TELEMETRY=0`). Neither is required to run Defenestrate.
8. Report to your user what you installed, where, and the test results.
   Nothing in this package needs credentials, installs, or elevation to
   set up, and nothing should be changed outside the two folders above
   without your user asking.
