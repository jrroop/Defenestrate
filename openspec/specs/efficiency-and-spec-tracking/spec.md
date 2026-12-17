# efficiency-and-spec-tracking Specification

## Purpose

Defenestrate uses Graphify for efficiency — a queryable knowledge
graph of the codebase instead of grepping and re-reading files — and
OpenSpec for spec tracking, so behavior changes are proposed,
reviewed, and archived against a source of truth in the repo.

## Requirements

### Requirement: Query the graph before grepping

WHERE a `graphify-out/graph.json` exists for the target project, THE
SYSTEM SHALL query the graph (explain, path, neighbors) to understand
structure and impact before falling back to grep or reading files
wholesale.

#### Scenario: Understanding a workflow's dependencies

- **WHEN** preflight needs to know what a skill's scripts call
- **THEN** the agent queries the graph first and reads only the files
  the graph points to

### Requirement: Graph freshness

IF the graph is older than the newest source file it covers, THEN
THE SYSTEM SHALL refresh it (`graphify update`) before relying on it,
or state plainly that answers come from a stale graph.

#### Scenario: Code changed since graph build

- **WHEN** source files changed after `graph.json` was written
- **THEN** the agent updates the graph or flags the staleness in its
  report

### Requirement: Specs are the source of truth

WHERE a project has an `openspec/` directory, THE SYSTEM SHALL read
`openspec/specs/` as current truth before changing behavior, and
SHALL record behavior changes as a change proposal under
`openspec/changes/` rather than editing specs directly.

#### Scenario: New checker rule

- **WHEN** a new compatibility rule is added to `defenestrate.py`
- **THEN** a change proposal with delta specs exists, and archiving
  it merges the delta into `openspec/specs/`

### Requirement: Optional, never blocking

IF Graphify or OpenSpec is not installed on the host, THEN THE
SYSTEM SHALL proceed without it — neither tool is a runtime
dependency of preflight or execution — and SHALL classify installing
either as an `install` finding (winget/pipx/uv, user scope, verified
first), never a silent side effect.

#### Scenario: Fresh Windows machine

- **WHEN** neither `graphify` nor `openspec` is on PATH
- **THEN** preflight still runs, reports both as optional installs,
  and execution is not blocked
