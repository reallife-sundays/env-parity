# Env Parity

**Catch stale environment templates before teammates discover them during setup.**

Env Parity compares variable names across dotenv example files. It never echoes, expands, or sources values. Run locally with Python 3.10+ and no dependencies or API key.

## Demo

```sh
python3 env_parity.py baseline.env.example --against ci=ci.env.example --allow-extra CI_JOB
```

```text
ci: 2 matching
  missing: APP_REGION (baseline:3)
  extra: LEGACY_REGION (ci:3)
  allowed extra: CI_JOB (ci:4)
```

Set `APP_REGION` in the CI example, remove the stale name, and run again. Repeat `--against LABEL=FILE` to compare more templates. `--format json` is deterministic and includes line numbers; `--allow-extra NAME` intentionally ignores a named extra across all samples. It never waives a missing baseline key.

| Status | Meaning |
| --- | --- |
| 0 | All sample key sets match, excluding allowlisted extras. |
| 1 | At least one missing or unexpected name. |
| 2 | Invalid arguments, unreadable input, duplicate assignment, or unsupported syntax. |

## Codex skill

```sh
mkdir -p .agents/skills
git clone https://github.com/reallife-sundays/env-parity.git .agents/skills/env-parity
```

Start a fresh Codex session and say: “Use `$env-parity` to check our local and CI environment examples against the main template.” See [SKILL.md](SKILL.md).

Use non-secret samples. Names are included in output and may themselves be sensitive. The parser supports blank lines, comments, optional `export`, assignments and quoted multiline values; it deliberately does not implement full shell syntax, variable expansions, source directives, or continuation backslashes outside quotes. It validates key coverage, not whether values are correct or runtime variables are present. Only explicit files are read.

Run `python3 -m unittest -v`. MIT licensed.
