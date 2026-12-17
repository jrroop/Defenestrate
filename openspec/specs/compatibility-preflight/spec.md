# compatibility-preflight Specification

## Purpose

Before any workflow runs on Windows, Defenestrate statically checks
everything the workflow needs — skills, plugins, MCP servers, scripts,
and apps — for PowerShell compatibility, and classifies every finding
so execution can proceed without mid-run surprises.

## Requirements

### Requirement: Preflight before execution

WHEN a workflow is handed to Defenestrate, THE SYSTEM SHALL complete
compatibility preflight of every skill, plugin, MCP server, script,
and app the workflow needs before executing any step of it.

#### Scenario: Mac-written skill on Windows

- **WHEN** a skill contains bash shebangs, `sudo`, or Unix paths
- **THEN** preflight reports each incompatibility with file, line, and
  a classified fix before anything runs

### Requirement: Finding classification

THE SYSTEM SHALL classify every finding as exactly one of `auto`
(apply silently), `shim` (additive function only), `install` (winget,
ID verified on-machine first, user scope), `rewrite` (translate beside
the original), or `stop` (needs a human decision).

#### Scenario: Destructive alias trap

- **WHEN** a script uses `rm -rf` or `curl` expecting Unix semantics
- **THEN** the finding is classified `rewrite`, never `shim`, because
  shims must never shadow `rm`/`cp`/`mv`/`ls`/`cat`

### Requirement: Verdicts and exit codes

THE SYSTEM SHALL return exactly one verdict per preflight —
COMPATIBLE (exit 0), COMPATIBLE-WITH-SHIMS (exit 2), NEEDS-REWRITE
(exit 3), or BLOCKED (exit 4) — so callers can gate on the exit code
alone.

#### Scenario: Clean PowerShell workflow

- **WHEN** a workflow is already Windows PowerShell 5.1-clean
- **THEN** the verdict is COMPATIBLE and the exit code is 0

### Requirement: Secret redaction in findings

WHEN a finding excerpt contains a credential-shaped value, THE SYSTEM
SHALL redact the value before printing, logging, or writing evidence.

#### Scenario: Token in an MCP config

- **WHEN** an `mcp.json` contains an API key on a flagged line
- **THEN** the report shows the line with the key redacted
