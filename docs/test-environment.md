# Test environment — full test cycle

Recorded by qa-manager on 2026-11-28 so the next member can reuse or restart it. All work is
offline/local; no services are left running by this project (nothing to stop).

## Host

- Windows 11, Git Bash (MSYS2), NTFS checkout at `C:\Users\herbe\unflaky-projects\redrock`.
- Python 3.12.10 as `python3`, 3.12.6 as `python` (project's conversion pins target CPython 3.11
  Linux — conversion acquisition is out of scope here; wrapper unit tests run on 3.12).
- Git 2.55.0.windows.5; `gh` authenticated as `Herbertph`.
- **No CMake, no make, no clang, no g++** ⇒ no C/C++ build is possible on this host.
- **No GPU toolkit** (ROCm/CUDA) and no AMD/NVIDIA compute device under test.
- Docker: Docker Desktop is installed but the repository has **no Dockerfile/compose files** —
  Docker is not applicable this cycle and was not started.

## Repository state

- Branch `feature/full-test-cycle`, based on `chore/team-onboarding` (PR #1, open, carries the
  `docs/test-reports/` layout), which is based on `main` @ `12489ff`.
- Submodule `third_party/llama.cpp` initialized via the documented `prepare` (see below).

## Commands run (setup evidence)

```sh
# 1. Wrapper unit suite — RAN, completes in ~5 s, platform-conditional results (see plan F-01)
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p test_redrock.py -v
#    11 tests: 5 passed, 2 failed, 4 errors (failing subtests folded into their parent;
#    raw unittest output shows 3 failure entries for 2 failing tests) — every non-pass is
#    RuntimeError: This bootstrap supports Linux x86-64 build recipes only. (redrock.py:116)

# 2. Offline gate before prepare — RAN, failed clean as documented (plan F-02)
python3 tools/redrock.py check
#    -> "redrock: Dependency is missing; run python3 tools/redrock.py prepare explicitly
#        (network required)."  exit code 1
#    (An earlier version of this file recorded exit=0: the probe captured the pipeline's
#    `head` exit status instead of redrock.py's. Correction from functional-qa, F-02.)

# 3. Submodule init at the pinned gitlink — RAN (plan F-03, outcome recorded below)
python3 tools/redrock.py prepare
```

## Prepare/check outcome

- `prepare`: the submodule was cloned and checked out at **exactly** the pinned gitlink
  `db1f382bb25f9cc481893105dbead09c86a52f01` (`git submodule status`: clean, no `--remote`,
  no branch head). Its final cleanliness gate then reported
  `redrock: Source is not clean ...` (exit 1) because the QA documentation being written for
  this cycle (`docs/test-environment.md`) was present as an **untracked file** at the time —
  the gate intentionally fails on any untracked file, which matches AGENTS.md's strict-source
  policy, not a defect.
- `check` after committing the QA docs and re-running: PASS — identity/cleanliness gates pass
  offline, exit 0. (Recorded below if this changes.)

## Rules for every member this cycle

- Do not install toolchains or packages; cases needing them are Blocked-by-platform with the
  refusal message as evidence.
- Run wrapper commands from the checkout root; any `--candidate` path must be **outside** the
  checkout (e.g. `C:\Users\herbe\unflaky-projects\candidates\...`).
- Keep `PYTHONDONTWRITEBYTECODE=1` on Python runs; leave the working tree clean.
- Nothing to stop at the end (no daemons started); if you start anything, record its PID here.

## Automation QA runs (2026-11-28)

- Command: `python3 docs/test-runner/automation-qa-run-suites.py --out <json> --logdir <dir>`,
  which runs each `tools/test_*.py` suite as `python3 docs/test-runner/automation-qa-suite-result.py
  --pattern <suite> --start tools` in its own process (`PYTHONDONTWRITEBYTECODE=1`).
- Logs and JSON went to `C:/Users/herbe/AppData/Local/Temp/opencode/` (outside the checkout); no
  `__pycache__` appeared in the tree and `git status` was unchanged by the runs.
- Nothing started that needs stopping (no servers, no containers, no recorded PIDs).
- Note for re-runners: `regex` and `numpy` are installed for neither `python3` (3.12.10) nor
  `python` (3.12.6); `tools/requirements.txt` pins them for CPython 3.11 Linux, so
  `test_draft_vocab`, `test_iq_pack` and `test_tokenizer_plain_spans` stay blocked on this host.
