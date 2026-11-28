# Test plan — full test cycle (2026-11-28)

Cycle slug: `full-test-cycle`. Branch: `feature/full-test-cycle` (based on `chore/team-onboarding`, PR #1, which carries the QA folder layout).

## Subject under test

Redrock at commit `12489ff` (main): a Strata-family C++ inference-engine distribution for AMD/NVIDIA GPUs, whose own code is the `tools/redrock.py` wrapper (prepare/check/build), its unit suite, and the qualification/release records.

## Platform reality (drives the whole plan)

The host is **Windows 11, Git Bash, Python 3.12** with **no CMake, no make, no clang, no g++**. Redrock targets **Linux x86-64 only** and `tools/redrock.py` hard-refuses any other platform before touching anything (`redrock.py:116`). There are no Docker files, no web app, no UI, no model files, and no GPU toolkit here.

Consequence: engine builds, serving, GPU qualification and the upstream engine tests under `tests/` **cannot execute on this host**. This cycle tests what genuinely runs here and documents the rest as Blocked-by-platform with evidence — not as silent skips.

## In scope

1. The documented offline wrapper suite `tools/test_redrock.py` (11 tests) — execute and record per-test outcomes.
2. The remaining 12 `tools/test_*.py` unit suites — execute each individually; record pass/fail/error counts.
3. Wrapper offline gates on this host: `check` before `prepare` (must fail clean), `prepare` (pinned gitlink init), `check` after (must pass), and the platform refusal of `build` (must fail fast without creating anything).
4. Static consistency of the repo's claims: lock pins vs README hashes, release records presence and internal links, protocol documentation vs adapter source.
5. Flakiness: stable suites re-run 3×; `check` idempotency.

## Out of scope (recorded, not tested)

- Engine compilation, numerical parity, MTP, serving protocol at runtime, Inkling qualification, RX 7700 XT / A3000 targets — need Linux + ROCm/CUDA + the actual GPU.
- Model/pack acquisition and conversion — needs authorized model inputs; wheels are pinned to CPython 3.11 Linux only.
- Mobile/UI — the engines are headless with an empty UI asset table; no surface exists (mobile-qa records out of scope with evidence).

## Case matrix

Owner `functional-qa`:

| ID | Case | Expected |
| --- | --- | --- |
| F-01 | Run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p test_redrock.py -v`; record every test outcome | Suite executes; build-path tests fail via the Linux-only platform gate on this host — outcomes match the platform boundary, not silent errors |
| F-02 | `python3 tools/redrock.py check` on a checkout without the submodule | Clean explicit failure ("Dependency is missing; run prepare explicitly"), non-zero exit status, no files created/changed |
| F-03 | `python3 tools/redrock.py prepare` then `check` again | Prepare initializes `third_party/llama.cpp` at the pinned gitlink; check passes identity/cleanliness gates offline |
| F-04 | `python3 tools/redrock.py build --engine strata --backend hip --arch gfx1201 --candidate <tmp-outside-checkout>` | Fails fast with the Linux-only message; candidate directory not created; no writes inside the checkout |
| F-05 | Compare the three pinned hashes quoted in `README.md` (engine baseline, llama.cpp, RDNA4 head) against `redrock.lock.json` | Hashes match exactly |
| F-06 | Verify `releases/1.0.0.md` and `releases/1.0.0.json` exist and every `releases/` + `docs/` link in README/AGENTS/CLAUDE resolves in-repo | All present; no broken internal links |

Owner `api-qa`:

| ID | Case | Expected |
| --- | --- | --- |
| A-01 | Protocol verbs in `docs/BACKENDS.md` vs the protocol block in `PLAN.md` §1 | Same command/response verb sets (GEN/BGEN, STOP, QUIT, SAVE, RESTORE, VRAM; T/PP/DONE/ERR/FATAL) |
| A-02 | Grep `frontend/engine.hpp` for the verbs documented in `docs/BACKENDS.md` | Every documented command/response token appears in the adapter or engine source |
| A-03 | Headless adapter surface: OpenAI-style `/v1/chat/completions`, `/v1/models`, `/health` present in the adapter source (frontend/) | Routes present as documented |
| A-04 | Attempt any runtime protocol execution on this host | Not executable (no engine binary, no toolchain); record Blocked evidence for runtime protocol coverage |

Owner `mobile-qa`:

| ID | Case | Expected |
| --- | --- | --- |
| M-01 | Search for any UI/mobile surface (HTML/JS assets, web packaging, app targets in CMake, frontend UI asset table) | Confirmed absent; verdict "out of scope" with evidence |

Owner `automation-qa`:

| ID | Case | Expected |
| --- | --- | --- |
| AU-01 | Run all 13 `tools/test_*.py` suites individually with unittest; capture per-file counts | Machine-readable results in `docs/test-reports/raw/automation-qa-full-test-cycle.json`; no product code changed |
| AU-02 | Triage every non-passing test: (a) expected platform gate on Windows, (b) candidate defect | Each classified with file:line evidence; genuine defects filed as GitHub issues (never fixed by us) |
| AU-03 | Verify suite runs leave no artifacts inside the checkout (temp fixtures outside, `__pycache__` suppressed) | Working tree clean after runs (`git status` unchanged) |

Owner `regression-qa`:

| ID | Case | Expected |
| --- | --- | --- |
| R-01 | Re-run `test_redrock.py` 3×; diff per-test outcomes | Same outcome pattern every run; no flakiness |
| R-02 | Re-run every suite that passed in AU-01 3× | Identical results across runs |
| R-03 | Run `redrock.py check` twice after prepare | Same result both times; idempotent |
| R-04 | Cross-check all members' raw JSON totals against their reports | Totals consistent; mismatches reported to qa-manager |

## Definition of done

- Every case above is Passed, Failed (with a filed issue number) or Blocked (with what was tried) — nothing silent.
- Each member's raw results in `docs/test-reports/raw/<member>-full-test-cycle.json`; progress counters in `docs/test-reports/progress/<member>.json`.
- I consolidate into `docs/test-reports/full-test-cycle.md` + `full-test-cycle.results.json` in one commit, and deliver the verdict to Herbert.

## Known environment constraints (from onboarding probes)

- Python 3.12.10 (`python3` in Git Bash) / 3.12.6 (`python`); conversion-tool pins target CPython 3.11 Linux — pip acquisition of `tools/requirements.txt` is out of scope on this host.
- No C/C++ toolchain ⇒ any case requiring compilation is Blocked-by-platform, documented per case with the refusal message.
- Docker: no compose/Dockerfile in the repo — Docker Desktop not applicable this cycle.
