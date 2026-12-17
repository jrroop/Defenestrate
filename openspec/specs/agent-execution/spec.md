# agent-execution Specification

## Purpose

After preflight, Defenestrate executes the workflow in one
uninterrupted flow: safe fixes are already applied, and everything
that needs a human was asked once, up front.

## Requirements

### Requirement: One batched ask

IF preflight produces any `stop` findings (elevation, credentials,
destructive actions, spending, reboot, security changes), THEN THE
SYSTEM SHALL batch all of them into a single ask before execution
starts, and SHALL NOT interrupt mid-run for a decision preflight
could have surfaced.

#### Scenario: Workflow needs admin and a credential

- **WHEN** preflight finds both an elevation step and a credential
  prompt in the workflow
- **THEN** the user gets one combined ask, and execution after
  approval runs without further prompts

### Requirement: Security lines never move for flow

THE SYSTEM SHALL NOT weaken machine security to keep a workflow
moving: execution policy changes are `-Scope Process` only, and
download-and-execute, self-elevation, and Defender/SmartScreen
changes are always `stop` findings.

#### Scenario: Install script pipes curl into a shell

- **WHEN** a setup script contains `curl ... | sh` or
  `iex (irm ...)`
- **THEN** preflight classifies it `stop` and the agent never runs it
  as-is

### Requirement: Host preference order

WHEN a workflow step can run in more than one shell, THE SYSTEM SHALL
prefer native Windows PowerShell, then pwsh 7, then Git Bash, then
WSL, then a Linux host, in that order.

#### Scenario: Bash script with a PowerShell equivalent

- **WHEN** a step exists as both `setup.sh` and `setup.ps1`
- **THEN** the agent runs the `.ps1` and treats the `.sh` as reference

### Requirement: Evidence for done

WHEN a run finishes, THE SYSTEM SHALL leave evidence — commands run,
exit codes, and hashes of produced artifacts — rather than asserting
success in prose.

#### Scenario: Preflight on a new host

- **WHEN** `Invoke-Defenestrate.ps1` runs on a Windows machine
- **THEN** it writes an evidence JSON with host facts, findings, and
  the verdict exit code
