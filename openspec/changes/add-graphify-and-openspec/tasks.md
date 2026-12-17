# Tasks

- [x] Install OpenSpec CLI and `openspec init --tools none`
      (check: `openspec list --specs` runs)
- [x] Write EARS specs: compatibility-preflight, agent-execution,
      efficiency-and-spec-tracking (check: `openspec validate`)
- [x] Install Graphify and generate `graphify-out/` over the repo
      (check: `graphify explain` answers from graph.json)
- [x] Wire both into AGENT.md, skill/SKILL.md, README, INSTALL.md
      (check: grep finds graphify/openspec in each)
- [x] Checker reports graphify/openspec as optional installs
      (check: tests pass, example verdicts unchanged)
- [x] Push to GitHub and read back (check: commit SHA + tree listing)
