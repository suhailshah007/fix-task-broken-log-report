# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

This is a single **task definition** for an agentic-coding benchmark/eval harness (Harbor/Dynamo-style task format — `task.toml` metadata schema, `[task]`/`[metadata]`/`[verifier]`/`[agent]`/`[environment]` sections). It is not an application — it's a self-contained "exercise" that gets handed to a coding agent under test, run inside a Docker container, and then graded by an independent verifier.

The task (`dynamo/log-report`, category `data_processing_and_etl`): parse an Apache-style access log at `/app/data/access.log` and write a JSON summary to `/app/report.json` with exactly three keys — `total_requests` (int), `unique_ips` (int), `top_path` (str, most frequent request path).

## Repository layout and how the pieces fit together

- `instruction.md` — the exact prompt given to the agent being tested. Any change here changes the task the agent must solve; keep it in sync with `tests/test_outputs.py`.
- `task.toml` — task metadata consumed by the harness: artifact paths to collect (`artifacts`), timeouts for agent/verifier, environment resource limits, and descriptive metadata used for cataloging tasks.
- `environment/` — the Docker build context the agent operates in.
  - `Dockerfile` — builds from `python:3.13-slim-bookworm`, installs `pytest`/`pytest-json-ctrf`, and copies `data/` into `/app/data` (this is where the agent's `/app/data/access.log` comes from).
  - `data/access.log` — the fixed input fixture. It is intentionally tiny (6 lines, 3 distinct IPs) so the correct answer is easy to hand-verify.
- `solution/` — the reference ("oracle") solution demonstrating one valid way to solve the task.
  - `solve.py` — reads `/app/data/access.log`, counts total lines, unique client IPs (first whitespace-separated token per line), and the most common request path (extracted via a regex matching the HTTP method + path inside the quoted request field); writes the three-key JSON to `/app/report.json`.
  - `solve.sh` — trivial entrypoint invoking `solve.py` (assumes it's mounted at `/solution/solve.py`).
- `tests/` — the verifier that grades whatever the agent produced.
  - `test.sh` — the verifier entrypoint: runs `pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA`, then writes `1` or `0` to `/logs/verifier/reward.txt` depending on pass/fail. Note the hardcoded absolute container paths (`/tests`, `/logs/verifier`) — this script is meant to run inside the verifier container, not directly from a repo checkout.
  - `test_outputs.py` — three pytest checks against `/app/report.json`: (1) file exists and is valid JSON, (2) it has exactly the three required keys with correct types, (3) the values match ground truth hand-computed from `environment/data/access.log` (`total_requests=6`, `unique_ips=3`, `top_path="/index.html"`).

**Golden rule when editing this task**: `instruction.md`, `environment/data/access.log`, `solution/solve.py`, and the `EXPECTED_*` constants in `tests/test_outputs.py` must all agree. Changing the log fixture requires recomputing the expected values (and vice versa); changing the required output schema requires updating instruction.md, the solution, and the test assertions together.

## Commands

There is no package manager/build step — this is plain Python 3 using only the standard library (`json`, `re`, `collections.Counter`).

Run the reference solution and verifier locally (paths are hardcoded to `/app` and `/tests`, so mirror the container layout, e.g. via a scratch dir or by adjusting `REPORT_PATH`/log path for a quick check):

```bash
# Build the task's environment image
docker build -t log-report-env -f environment/Dockerfile environment

# Exercise the reference solution against the fixture data
mkdir -p /app/data && cp environment/data/access.log /app/data/access.log
python3 solution/solve.py          # writes /app/report.json

# Run the verifier's assertions directly with pytest
pytest tests/test_outputs.py -rA

# Run the full verifier script as the harness would (needs /tests and /logs/verifier writable)
bash tests/test.sh
```

To run a single verifier check: `pytest tests/test_outputs.py::test_criterion_3_report_values_match_ground_truth -rA`.

## Conventions

- Do not commit local run artifacts. `jobs/` (per-run harness logs/configs/results from local task executions) is gitignored — it was previously committed by mistake and later removed (see git history); never re-add it.
- `/app/data/access.log` must never be modified by a solution — this is stated explicitly in `instruction.md` and is part of what's implicitly being graded (the verifier recomputes ground truth from that same file).
- Keep `solution/solve.py` correct — it is the oracle. A prior commit history shows a deliberate bug (`total_requests: 999`) was introduced to confirm the verifier catches wrong output, then reverted; if you intentionally break the solution to test the verifier, always revert it before merging.
