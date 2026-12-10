# BINUSMAYA LMS Agent v2.0

A browser-assisted learning workflow skill for T3 Code / Codex and Microsoft Playwright MCP. Not affiliated with BINUS. This is a skill, deterministic ledger validator and offline regression suite, not a deployed autonomous browser application.

## Quick start
1. Create a dedicated owner-authorized workspace. Copy this directory into it and load SKILL.md as an agent skill (consult your runtime's supported skill paths).
2. Configure Playwright MCP with the official instructions in references/browser.md. Connect to an explicitly authorized browser tab. Login/MFA remains with the student.
3. Read LAUNCH_PROMPT.md and references/scope.json; adjust scope locally for future terms. Do not commit live records, credentials, student materials or evidence.
4. Run `python -m unittest discover -s tests -v` (Python 3.10+, no external dependencies).
5. Start in discovery mode, copy templates/ledger.json into private `runs/`, and validate with `python validate_ledger.py runs/ledger.json`. Use `--require-coverage` for full inventory and `--require-complete` for completion claims; an empty ledger is never a complete run.

## Evidence boundaries
Observed screenshot labels and historical dates are not a live DOM contract. Read public BINUS and Microsoft sources in references/browser.md. No actual LMS login, browser compatibility, or academic completion is asserted by offline tests. Live learning, assessed submissions, and forum participation remain genuine student actions; AI restrictions override generic goals.

## Files
- SKILL.md: operating instructions
- LAUNCH_PROMPT.md: T3 launch contract
- references/: scope, activity handlers, browser setup, audit and state machine
- templates/ledger.json: schema v2 skeleton
- validate_ledger.py: strict structural validation, deadline scheduling and atomic checkpoint utility
- tests/: offline regression tests
