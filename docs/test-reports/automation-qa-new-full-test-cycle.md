# Automation QA — new full test cycle (2026-11-28)

Member: `automation-qa`. Branch: `feature/new-full-test-cycle`. Plan cases: AU-01, AU-02, AU-03
(`docs/test-plan.md`). Subject: `main` @ `12489ff`; the only commit this member added is
`docs/test-runner/` (test tooling, no product or project test code touched).
Machine-readable results: `docs/test-reports/raw/automation-qa-new-full-test-cycle.json`.

## What was built (AU-01)

| File | Role |
| --- | --- |
| `docs/test-runner/automation-qa-container-suites.sh` | One command: fresh out-of-checkout clone → submodule update → pinned-gitlink check → one `python:3.11-slim` run → clone-clean check → exit status = number of non-passing suite runs |
| `docs/test-runner/automation-qa-run-suites.py` | Runs every `tools/test_*.py` suite in its own process, writes per-suite JSON and one verbose unittest log per suite run outside the checkout (`--repeat N`, `--suite <file>`) |
| `docs/test-runner/automation-qa-suite-result.py` | Per-suite runner: verbose unittest output to stderr (evidence log), one JSON object on stdout, subtests folded into their parent test |

Each suite runs in a fresh `unittest` process, so an import error or crash in one suite cannot hide
another suite's result. All logs and JSON stay outside the checkout; the clone is verified clean
after every run.

## Environment actually used

Docker Desktop 29.0.1, `python:3.11-slim` (Linux x86-64, CPython 3.11), git inside the container,
`tools/requirements.txt` installed with `--require-hashes --only-binary=:all: --no-deps`
(NumPy 2.3.4, regex 2025.11.3) and `gguf-py` from the pinned submodule
`third_party/llama.cpp` @ `db1f382bb25f9cc481893105dbead09c86a52f01`. `PYTHONDONTWRITEBYTECODE=1`
on every run. No toolchain on the host, no services, no ports (port 4646 never used), no model
downloads. The checkout is a git worktree, so the container always mounts a plain clone outside the
checkout — exactly the recipe in `docs/test-environment.md`.

Reproduce (one command, any branch state):

```sh
bash docs/test-runner/automation-qa-container-suites.sh \
  --out "$LOCALAPPDATA/Temp/opencode/au-out/run1"          # add --no-clone to reuse the clone
```

## AU-01 — one-command container suite runner: Passed

13 suites discovered, all executed through the runner in three separate invocations
(`run1` with the clone step, `run2`/`run3` with `--no-clone`). Per-suite JSON and logs written
outside the checkout under `$LOCALAPPDATA/Temp/opencode/au-out/run{1,2,3}/`; the mounted clone was
clean after every run.

## AU-02 — full-suite baseline, 3 complete runs: Passed (1 known defect reproduced)

| Run | Suites | Tests | Passed | Not passed | Skipped | Non-passing suite runs |
| --- | --- | --- | --- | --- | --- | --- |
| run1 | 13 | 100 | 99 | 1 | 0 | 1 |
| run2 | 13 | 100 | 99 | 1 | 0 | 1 |
| run3 | 13 | 100 | 99 | 1 | 0 | 1 |

**Flake delta: none.** For every suite (tests run, passed, not passed, exit code) the outcome is
identical in all three runs; no test changed state between runs.

Per-suite result (identical in all runs):

| Suite | Tests | Passed | Not passed |
| --- | --- | --- | --- |
| test_bench_eviction.py | 14 | 14 | 0 |
| test_check_isa_guard.py | 9 | 9 | 0 |
| test_draft_vocab.py | 4 | 4 | 0 |
| test_glm_draft_fetch.py | 10 | 10 | 0 |
| test_iq_pack.py | 24 | 24 | 0 |
| test_make_profile.py | 7 | 7 | 0 |
| test_make_profile_mix.py | 2 | 2 | 0 |
| test_polystrata_names.py | 2 | 1 | 1 |
| test_qualify_inkling.py | 4 | 4 | 0 |
| test_redrock.py | 11 | 11 | 0 |
| test_source_nul_bytes.py | 2 | 2 | 0 |
| test_strata_inspect.py | 6 | 6 | 0 |
| test_tokenizer_plain_spans.py | 5 | 5 | 0 |
| **total** | **100** | **99** | **1** |

The single non-pass is `test_polystrata_names.Names.test_nothing_is_left_to_rename`:
`python tools/polystrata_names.py --check` still lists 9 tracked files (`PLAN.md`, `README.md`,
`SPEC.md`, `UPSTREAM.md`, `docs/DEEPSEEK41.md`, `docs/HY4.md`, `docs/MEMORY_LAYOUT.md`,
`docs/MODEL-FILES.md`, `tools/dsv41/pack_gguf.py`) and exits 1 against an assertion of 0. That is
the already-open **issue #5**, reproduced unchanged; nothing was fixed and no new issue was filed.

### Comparison with the prior host-only cycle

| | Prior cycle (Windows host, no Docker) | This cycle (Linux container) | Delta |
| --- | --- | --- | --- |
| Suites | 13 | 13 | 0 |
| Tests executed | 70 | 100 | **+30** |
| Passed | 59 | 99 | +40 |
| Non-passing tests | 11 (3 failed + 8 errors) | 1 (1 failed) | **−10** |
| Skipped | 0 | 0 | 0 |

The container removes the platform gate and the POSIX gaps: `test_redrock.py` 5→11 passed,
`test_qualify_inkling.py` 3→4 passed. The pinned wheels unlock parameterised tests:
`test_iq_pack.py` 1→24, `test_tokenizer_plain_spans.py` 1→5, `test_draft_vocab.py` 1→4.
Note on the plan's "12 non-passes" for the prior cycle: that number counts unittest failure
entries; `test_redrock.py` produced 3 entries for 2 failing tests, so 11 distinct non-passing tests
is the accurate figure.

## AU-03 — `docs/test-environment.md` reproducibility: Passed

A **fresh** clone (`$LOCALAPPDATA/Temp/opencode/redrock-qamanager-repro-clone`) with the submodule at
the pinned gitlink, then the recipe block from `docs/test-environment.md` executed verbatim
(`python:3.11-slim`, `apt-get` git, git identity, pinned wheels with `--require-hashes`, `gguf-py`,
`PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tools -p 'test_*.py'`):

```
Ran 100 tests in 30.979s
FAILED (failures=1)   # test_nothing_is_left_to_rename, issue #5
```

That is exactly the recorded baseline (100 tests / 99 passed / 1 failed), so the documented recipe
reproduces the cycle baseline from scratch. The clone was clean afterwards. The full recipe log is
at `$LOCALAPPDATA/Temp/opencode/au-out/au03/recipe.log`.

## Defects and issues

- No new defect found by this member.
- Issue #5 reproduced in every run and in the fresh-clone reproduction; it stays open, untouched.
- No new GitHub issue was needed.

## Limitations

- Compilation, serving and runtime token-protocol execution remain out of scope (no ROCm/CUDA
  toolchain and no GPU in Docker on this host); AU-01…AU-03 only cover the offline suite.
- Container runs need network for the clone's submodule fetch and pip; that matches the documented
  environment and is not a product dependency.
- Suites take ~31 s in total; a full one-command run including the fresh clone takes a few minutes
  (submodule download dominates).
