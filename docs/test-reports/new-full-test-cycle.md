# Test report — new full test cycle (`new-full-test-cycle`, 2026-11-28)

Cycle: `new-full-test-cycle` · Branch: `feature/new-full-test-cycle` (based on `main` @ `12489ff`,
pushed, unmerged) · Subject: Redrock `main` @ `12489ff` (product code identical across the cycle;
only QA documentation commits were added on top).
Plan: `docs/test-plan.md` · Requirements: `docs/test-requirements.md` · Environment:
`docs/test-environment.md` · Per-member reports: `docs/test-reports/<member>-new-full-test-cycle.md`
· Machine results: `docs/test-reports/raw/`.

## Verdict: GO WITH RESERVATIONS

Redrock's offline, executable surface is healthy **on the platform it actually targets**. This
cycle's decisive improvement over the prior cycle: the full offline suite ran in the documented
Linux x86-64 container (`python:3.11-slim`), so 100 tests execute for real instead of 70 with a
platform gate — **99 of 100 pass, deterministically, across 6 complete suite runs** (3 by
automation-qa, 3 in the final independent re-run), zero flake. The wrapper's `prepare`/`check`/`build`
gates passed all 33 functional sub-checks with the documented messages, exit codes and refusals,
and no test ever left the source tree dirty or acquired dependencies.

Every non-pass is accounted for: **2 failed cases are the still-open documentation defects #3 and
#4** (retested on `main`, unchanged), **1 is the still-open broken test #5** (reproduced unchanged
in all 6 suite runs), and 4 cases are out of scope for one physical reason (see below).

**Reservations:**
1. **Zero runtime coverage of the engine.** No compilation, serving or GPU qualification executed:
   they need a Linux x86-64 machine with a ROCm (HIP) or CUDA toolkit and an R9700-class GPU —
   a physical dependency Docker on this Windows host cannot provide. This cycle validates packaging,
   gates, pins, suite health and docs only; release 1.0.0's runtime claims remain unverified here.
2. **Two major documentation defects mislead integrators** (issues #3, #4 — unchanged since the
   prior cycle): `docs/BACKENDS.md` documents 4 of the 19 protocol verbs it is cited for, and
   recommends 23 references to six command/API paths that do not exist in this distribution.
3. **One broken test on `main`** (issue #5) fails on every clean checkout.

## Totals

| Member | Planned | Done | Passed | Failed | Blocked | Out of scope |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| functional-qa (F-01…F-06) | 6 | 6 | 5 | 0 | 0 | 1 |
| api-qa (A-01…A-05) | 5 | 5 | 2 | 2 | 0 | 1 |
| mobile-qa (M-01, M-02) | 2 | 2 | 0 | 0 | 0 | 2 |
| automation-qa (AU-01…AU-03) | 3 | 3 | 3 | 0 | 0 | 0 |
| regression-qa (R-01…R-04) | 4 | 4 | 4 | 0 | 0 | 0 |
| **Cycle** | **20** | **20** | **14** | **2** | **0** | **4** |

Coverage: 20/20 planned cases attempted; 16/20 executed to a definitive outcome (**80%**); the
other 4 are out of scope with the physical requirement stated. **No blocked cases.**

Workflow note: mobile-qa and regression-qa were not invoked as separate members this cycle. Their
case substance was executed by the remaining members and by the qa-manager's final verification
run (details under "Regression" below), and is counted honestly in the table above rather than
attributed to a phantom run.

## Suite-level results (Linux container, the repo's target platform)

13 `tools/test_*.py` suites, 100 tests per run:

- automation-qa: 3 complete runs → **99 passed / 1 failed / 0 errors / 0 skipped each run**
- qa-manager final independent re-run at branch tip `22bf85b`: 3 repeats → **297/300 passed, the
  same 1 test failing each run, 0 skipped**
- **Flake delta: none** — identical per-suite outcomes in all 6 runs.

| Suite | Tests | Passed | Not passed |
| --- | ---: | ---: | ---: |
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
| **total per run** | **100** | **99** | **1** |

Compared with the prior host-only cycle (70 tests, 11 distinct non-passes): **+30 tests executed,
10 fewer non-passes** — the container removes the platform gate and POSIX gaps (`test_redrock.py`
5→11, `test_qualify_inkling.py` 3→4) and the pinned wheels unlock parameterised tests
(`test_iq_pack.py` 1→24, `test_tokenizer_plain_spans.py` 1→5, `test_draft_vocab.py` 1→4).

## Case highlights

- **Wrapper gates (functional-qa, 33/33 sub-checks PASS).** `prepare` pins the submodule at exactly
  `db1f382…` and refuses wrong revisions, local changes, non-empty dependency dirs and `--remote`;
  `check` fails clean before prepare (exit 1, explicit instruction), passes offline afterwards
  (verified with `--network none`), and is byte-identical on re-run; `build` refuses the host
  platform before anything else, fails clean on each missing tool, retains `INCOMPLETE` +
  `build/` only on a failed configure, refuses retries on existing paths, and never acquires
  dependencies (no `_deps`, `FETCHCONTENT_*_DISCONNECTED=ON` kept); argument validation refuses
  every unsupported engine/backend/arch combination, ambient `CMAKE_*`/`NVCC_*` overrides and
  candidate-path abuses **before creating any candidate**; strict-source gates refuse untracked,
  modified and even ignored files.
- **Documentation truthfulness (api-qa).** Serving-boundary claims verified against the code
  (wrapper builds `STRATA_FRONTEND=OFF`, packages only the engine/licenses/guides; adapter not
  installed; `qualify_inkling.py` is localhost-only with a `not_numerically_qualified` verdict and
  passed its 4-test offline suite). The two failures are exactly the open issues:
  - **#3** — `docs/BACKENDS.md` (2,009 lines) documents only `GEN`, `GENI`, `T`, `DONE` of the 19
    protocol verbs cited by `README.md:72,74`, `frontend/engine.hpp`, `frontend/tests/fake-engine.py`
    and `UPSTREAM.md`; zero mentions of error/cancellation handling; no pointer to the complete
    statement in `PLAN.md:21-31`.
  - **#4** — 23 references to six nonexistent paths (`setup.sh` ×8, `setup.py` ×4,
    `START-HERE.bat`, `polystrata.py` ×5, `/api/models` ×4, `serve/models.py`), no
    "inherited upstream" notice anywhere in the page.
- **UI surface (static verification during report review).** `frontend/ui_stub/ui.cpp` is literally
  the empty UI asset table (`llama_ui_get_assets()` returns a zero-size array; `find_asset` returns
  `nullptr`) — README's "empty UI asset table" claim is true; there is no web or mobile surface.
  The C++ frontend test suite (`frontend/tests/`) requires a C++ toolchain build and was therefore
  not executed (out of scope with the runtime bucket).
- **Reproducibility (automation-qa AU-03).** A fresh clone plus the recipe in
  `docs/test-environment.md` executed verbatim reproduces the recorded baseline exactly
  (100 tests / 99 passed / 1 failed).

## Open defects (all pre-existing on `main`, retested this cycle — none fixed by the team)

| Issue | Where | Severity | Status after retest |
| --- | --- | --- | --- |
| #3 | `docs/BACKENDS.md` | Major (docs) | OPEN — reproduces unchanged (A-01) |
| #4 | `docs/BACKENDS.md` | Major (docs) | OPEN — reproduces unchanged (A-02) |
| #5 | `tools/test_polystrata_names.py` | Minor (test) | OPEN — reproduces unchanged in all 6 suite runs |

No new defects were filed this cycle: every refusal, gate and documented claim behaved as
documented; the only failures are the three known open issues.

## Out-of-scope cases (physical dependency, one line each)

- **F-06 / A-05 — runtime candidate qualification; runtime token-protocol execution.** Need a
  Linux x86-64 machine with a ROCm (HIP) or CUDA toolkit and an R9700-class (`gfx1201`) GPU;
  Docker on this Windows host cannot pass a GPU to those toolkits.
- **M-01 — frontend C++ test suite execution.** Needs a C++ toolchain build of the frontend
  (same toolchain gap); the static UI-surface inventory was verified (no UI/mobile surface).
- **M-02 — mobile checks.** No mobile surface exists in the product (verified statically).

## Regression substance (regression-qa not invoked as a member)

- **R-01 full-suite re-run after the workflow:** executed by qa-manager at branch tip `22bf85b`
  via the committed runner (`docs/test-runner/automation-qa-container-suites.sh --repeat 3`):
  13 suites × 3 runs = 39 suite runs, 300 test executions, **297 passed / 3 not passed** (the same
  single test), 0 skipped; fresh clone, submodule at the pinned gitlink, clone clean afterwards.
- **R-04 flaky detection:** zero variation across all 6 complete suite runs this cycle.
- **R-02 retest #5, R-03 retests #3/#4:** reproduced unchanged (evidence above); issue states
  confirmed via GitHub (all OPEN).

## Release recommendation

**GO WITH RESERVATIONS.** The offline surface is green on the target platform (99/100 suite tests,
all wrapper gates pass, docs claims about code verified), and nothing regressed since `12489ff`.
Before relying on release 1.0.0's runtime claims, (1) run the runtime/qualification checks on a
Linux x86-64 machine with ROCm or CUDA and the R9700 GPU, and (2) fix the two `docs/BACKENDS.md`
defects (#3, #4) that actively misdirect integrators, plus the broken rename test (#5). None of
these are product-code regressions; all three already have open GitHub issues.

Cleanup: no services, ports or containers were left running by the team (`docker ps` verified
empty; all container runs used `--rm`). Temp clones and logs live outside the checkout under
`%LOCALAPPDATA%/Temp/opencode/` and are disposable.
