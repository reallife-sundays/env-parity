---
name: env-parity
description: Check that explicit dotenv example templates document the same environment variable names without showing values. Use for local, container, and CI setup handoffs. Not for secret inspection or runtime environment debugging.
---

# Env Parity

Identify the authoritative template from project docs or the user. Do not silently equate an actual runtime environment with the documented examples. Use explicit sample paths; do not inspect the current environment or deployment secrets.

Run `python3 <skill-directory>/env_parity.py BASE --against local=LOCAL --against ci=CI --format json`, adding only relevant samples. Exit 1 means key mismatch and 2 means invalid input. Do not report input failures as drift. Missing keys reference the baseline line; extras reference each sample line. Only allowlist extras whose scope is already documented or approved. If the intended authority is unclear, surface the ambiguity before proposing a rename. Don't infer a configuration change merely from matching names or print the values.
