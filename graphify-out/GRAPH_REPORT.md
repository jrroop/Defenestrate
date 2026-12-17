# Graph Report - defenestrate  (2026-12-17)

## Corpus Check
- 22 files · ~9,532 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 3 file(s) not represented in the graph (top: (none) 3)

## Summary
- 160 nodes · 173 edges · 21 communities (14 shown, 7 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- defenestrate.py
- Requirements
- Requirements
- Requirements
- ADDED Requirements
- PowerShell compatibility matrix
- Defenestrate
- Defenestrate
- files
- Add Graphify and OpenSpec
- config.yaml
- skill.yaml
- Defenestrate
- Design
- setup.sh
- incompatible-skill/SKILL.md
- INSTALL.md
- tasks.md

## God Nodes (most connected - your core abstractions)
1. `scan()` - 17 edges
2. `TestExamples` - 8 edges
3. `Defenestrate` - 8 edges
4. `json_findings()` - 7 edges
5. `main()` - 7 edges
6. `PowerShell compatibility matrix` - 7 edges
7. `Defenestrate` - 6 edges
8. `Requirements` - 5 edges
9. `Add Graphify and OpenSpec` - 5 edges
10. `Requirements` - 5 edges

## Surprising Connections (you probably didn't know these)
- None detected - all connections are within the same source files.

## Import Cycles
- None detected.

## Communities (21 total, 7 thin omitted)

### Community 0 - "defenestrate.py"
Cohesion: 0.12
Nodes (14): Finding, iter_files(), json_findings(), add(), kind_of(), main(), md_shell_lines(), redact() (+6 more)

### Community 1 - "Requirements"
Cohesion: 0.17
Nodes (11): agent-execution Specification, Purpose, Requirement: Evidence for done, Requirement: Host preference order, Requirement: One batched ask, Requirement: Security lines never move for flow, Requirements, Scenario: Bash script with a PowerShell equivalent (+3 more)

### Community 2 - "Requirements"
Cohesion: 0.17
Nodes (11): compatibility-preflight Specification, Purpose, Requirement: Finding classification, Requirement: Preflight before execution, Requirement: Secret redaction in findings, Requirement: Verdicts and exit codes, Requirements, Scenario: Clean PowerShell workflow (+3 more)

### Community 3 - "Requirements"
Cohesion: 0.17
Nodes (11): efficiency-and-spec-tracking Specification, Purpose, Requirement: Graph freshness, Requirement: Optional, never blocking, Requirement: Query the graph before grepping, Requirement: Specs are the source of truth, Requirements, Scenario: Code changed since graph build (+3 more)

### Community 4 - "ADDED Requirements"
Cohesion: 0.18
Nodes (10): ADDED Requirements, efficiency-and-spec-tracking Specification (delta), Requirement: Graph freshness, Requirement: Optional, never blocking, Requirement: Query the graph before grepping, Requirement: Specs are the source of truth, Scenario: Code changed since graph build, Scenario: Fresh Windows machine (+2 more)

### Community 6 - "PowerShell compatibility matrix"
Cohesion: 0.25
Nodes (7): Commands, Fix classes, Plugins and MCP servers, PowerShell compatibility matrix, PowerShell version traps (5.1 vs 7), Security lines that never move for flow, Shell syntax

### Community 7 - "Defenestrate"
Cohesion: 0.22
Nodes (8): Available connectors, Defenestrate, Execute without stalling, Handle findings by class, Leave evidence, Run the preflight gate before execution, Take the whole task, Use Graphify and OpenSpec when present

### Community 8 - "Defenestrate"
Cohesion: 0.29
Nodes (6): Defenestrate, Efficiency and spec tracking, Evidence, Execution, The preflight gate, Voice

### Community 9 - "files"
Cohesion: 0.33
Nodes (5): files, notes, npx, python3, @modelcontextprotocol/server-filesystem

### Community 10 - "Add Graphify and OpenSpec"
Cohesion: 0.33
Nodes (5): Add Graphify and OpenSpec, Impact, Out of scope, What Changes, Why

### Community 11 - "config.yaml"
Cohesion: 0.33
Nodes (5): context, rules, proposal, tasks, schema

### Community 12 - "skill.yaml"
Cohesion: 0.33
Nodes (5): category, description, include_in_prompt, name, title

### Community 13 - "Defenestrate"
Cohesion: 0.40
Nodes (4): Defenestrate, How a run goes, Pieces, Status, honestly

### Community 14 - "Design"
Cohesion: 0.50
Nodes (3): Alternatives considered, Decisions, Design

## Knowledge Gaps
- **3 isolated node(s):** `npx`, `python3`, `@modelcontextprotocol/server-filesystem`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 95 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What connects `npx`, `python3`, `@modelcontextprotocol/server-filesystem` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `defenestrate.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11942959001782531 - nodes in this community are weakly interconnected._