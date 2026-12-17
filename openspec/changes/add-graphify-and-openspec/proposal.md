# Add Graphify and OpenSpec

## Why

Two costs dominate agent work on a codebase: re-reading files to
understand structure (tokens and time), and losing track of intended
behavior as it changes (spec drift). Graphify fixes the first — a
local knowledge graph the agent queries instead of grepping. OpenSpec
fixes the second — specs in the repo as source of truth, changes as
reviewable proposals.

## What Changes

- `openspec/` initialized (schema: spec-driven) with project context
  and EARS requirements for compatibility-preflight, agent-execution,
  and efficiency-and-spec-tracking.
- `graphify-out/` generated over this repo (`graph.json`,
  `GRAPH_REPORT.md`, `graph.html`); refresh with `graphify update .`.
- `AGENT.md` charter and `skill/SKILL.md` gain an efficiency/spec
  section: query the graph before grepping, read specs before
  changing behavior, propose changes instead of editing specs.
- `defenestrate.py` host/tool detection now reports `graphify` and
  `openspec` availability as optional installs — never blocking.
- README and INSTALL.md document both integrations and install
  commands (`uv tool install graphifyy`, `npm install -g
  @fission-ai/openspec`).

## Out of scope

- Neither tool becomes a runtime dependency; preflight and execution
  work without them.
- No Graphify Cloud / hosted features, no OpenSpec Pro.
- Verdicts and exit codes unchanged.

## Impact

- Affected specs: efficiency-and-spec-tracking (new),
  compatibility-preflight (tool detection note).
- Exit-code impact: none.
