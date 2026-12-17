# Design

## Decisions

- **Graph committed, not just generated.** `graphify-out/graph.json`
  and `GRAPH_REPORT.md` ship in the repo so a receiving agent can
  query structure immediately, before installing anything. The graph
  is derived data; `graphify update .` regenerates it, and staleness
  is detectable by comparing mtimes (see spec).
- **Specs describe current behavior, not aspirations.** The initial
  `openspec/specs/` capture what v1.1 already does (verdicts, exit
  codes, one batched ask, security lines) in EARS form, so the first
  real change has a truthful baseline to delta against.
- **Optional installs, classified.** Graphify (`graphifyy` on PyPI,
  double-y; command is `graphify`) and OpenSpec
  (`@fission-ai/openspec` on npm, Node >= 20.19) are reported by the
  checker as `install` findings. On Windows, Graphify's MCP server
  (`python -m graphify.serve`) hits the usual `python` vs `py`
  launcher trap — the existing MCP rules already cover it.
- **No telemetry surprises.** OpenSpec collects anonymous usage stats
  by default; INSTALL.md notes `OPENSPEC_TELEMETRY=0`. Graphify code
  parsing is local (tree-sitter, no LLM); the semantic pass over docs
  uses the host agent's model.

## Alternatives considered

- Vector index / embeddings for codebase search: rejected — a graph
  is traversable and every edge is tagged EXTRACTED/INFERRED, which
  matches Defenestrate's evidence-first stance.
- Specs in README/AGENT.md only: rejected — no delta/archive
  mechanics, drift is invisible.
