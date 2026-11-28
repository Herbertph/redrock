# Test plan — new full test cycle (`new-full-test-cycle`)

Written by qa-manager on 2026-11-28. Subject: Redrock `main` @ `12489ff` (Qwen 1.0.0 baseline plus
the separately qualified Inkling Mini HIP record). Branch: `feature/new-full-test-cycle`.

Prior cycle context: the same `main` was tested earlier today on the Windows host only
(`feature/full-test-cycle`, PR #2, verdict GO WITH RESERVATIONS). Three defects were filed and are
still OPEN on `main`: #3 (BACKENDS.md protocol coverage), #4 (BACKENDS.md dead inherited surface),
#5 (broken rename test on a clean checkout). This cycle is **from scratch on `main`** and improves
on the prior one in one decisive way: the offline suite now runs on the platform the repo actually
targets, **Linux x86-64, inside a Docker container** (recipe in `docs/test-environment.md`), so
last cycle's 12 "platform-gated" non-passes are executed for real instead of being expected
failures.

## Proven baseline (qa-manager, before writing any test)

Full offline suite in `python:3.11-slim` + git + pinned wheels (`tools/requirements.txt`) +
`gguf-py` from the pinned submodule:

- **100 tests discovered and run; 99 passed; 1 failed** — `test_nothing_is_left_to_rename`
  (known open issue #5, still reproducing on `main`).
- On the Windows host the same discovery yields 70 tests with 12 non-passes (platform gate + POSIX
  APIs + missing Linux-only wheels). The container removes all of those; it is the primary
  execution environment this cycle. The host remains available for documentation review and
  sanity runs.

## Scope

In scope (offline, executable on this host + container):

1. Wrapper offline gates: `prepare`, `check`, argument validation, refusal gates
   (wrong state, untracked/modified sources, existing candidate paths, ambient `CMAKE_*`/`NVCC_*`,
   missing tools, unsupported combos). Container runs where the Linux gate must pass.
2. Full offline unit suite (13+ suites, 100 tests) on Linux, with flake detection via repeats.
3. Documentation cross-checks: `docs/BACKENDS.md` vs `frontend/engine.hpp`/`UPSTREAM.md`/README
   (retest of #3 and #4), serving-boundary claims, inherited-content audit.
4. Headless frontend surface: fake-engine tests, UI-asset emptiness claim.
5. Retests of open issues #3, #4, #5 against `main`.

Out of scope (physical dependency the host cannot satisfy — counted as `outOfScope`):

- Engine compilation, serving, token-protocol runtime execution, GPU/numerical qualification,
  model/pack acquisition. Requires a Linux x86-64 machine with ROCm or CUDA toolchain and an
  R9700-class GPU; not achievable via Docker on this Windows host. One line in the report will
  state the hardware needed.
- Managed installation/serving integration (explicitly not part of Redrock's boundary).

## Case assignment

### functional-qa — F-01…F-06

| Case | What |
| --- | --- |
| F-01 | `prepare` on a clean checkout: initializes the submodule at exactly the pinned gitlink `db1f382…`; refuses an existing checkout at another revision, with local changes, and with `--remote` |
| F-02 | `check` gate: fails clean (exit 1, explicit instruction) before `prepare`; passes offline after `prepare`; idempotent (two consecutive runs, byte-identical outcome) |
| F-03 | `build` on the host: platform gate fires before any candidate work; **in the container**: clean explicit failure on missing HIP/CUDA tools, `INCOMPLETE` marker behavior, no dependency acquisition, no candidate for a refused path |
| F-04 | Build argument validation: unsupported engine/backend/arch combos, existing candidate path, ambient `CMAKE_*`/`NVCC_*`/compiler overrides refused before candidate creation |
| F-05 | Strict-source gates: untracked file in the tree and a modified tracked source both make `check`/`build` refuse |
| F-06 | Runtime candidate qualification — **out of scope** (needs Linux host + ROCm/CUDA + R9700 GPU) |

### api-qa — A-01…A-05

| Case | What |
| --- | --- |
| A-01 | Protocol documentation completeness — **retest of issue #3**: does `docs/BACKENDS.md` on `main` document the 12 verbs cited by `README.md`, `frontend/engine.hpp`, `frontend/tests/fake-engine.py`, `UPSTREAM.md`? |
| A-02 | Inherited dead-surface audit — **retest of issue #4**: `setup.sh`/`START-HERE.bat`/`polystrata.py --list-models`/`/api/models*` references on `main`, presence or absence of an "inherited upstream" notice |
| A-03 | Serving-boundary cross-check: README §Serving claims vs repo reality (adapter not built by the wrapper; `docs/BACKENDS.md` retention; `tools/qualify_inkling.py` scope claims) |
| A-04 | `tools/qualify_inkling.py` offline contract: static review plus any executable offline path (argument checks, refusal to download, platform-dependent parts run in the container) |
| A-05 | Runtime token-protocol execution against a real engine — **out of scope** (GPU + toolchain) |

### mobile-qa — M-01…M-02

| Case | What |
| --- | --- |
| M-01 | UI surface inventory: verify the headless adapter ships an empty UI asset table (no web UI), enumerate any UI-adjacent surface, and run `frontend/tests` fake-engine suite in the container |
| M-02 | Mobile checks — **out of scope record** (no mobile surface exists in the product) |

### automation-qa — AU-01…AU-03

| Case | What |
| --- | --- |
| AU-01 | One-command reproducible suite runner for the container (script under `docs/test-runner/`), producing per-suite JSON + logs outside the checkout |
| AU-02 | Full-suite baseline: 3 complete runs in the container, machine results + flake deltas; comparison table vs the prior cycle's host-only results (70 tests/12 non-passes → 100 tests/? non-passes) |
| AU-03 | `docs/test-environment.md` reproducibility: a fresh clone + recipe executed exactly as written reaches the recorded baseline |

### regression-qa — R-01…R-04

| Case | What |
| --- | --- |
| R-01 | Full-suite re-run in the container after the whole workflow (independent of automation-qa's baseline) |
| R-02 | Retest of issue #5 (`test_nothing_is_left_to_rename`) on `main`: reproduce, confirm open, no product change |
| R-03 | Retest of issues #3 and #4 on `main`: confirm the documented defects still exist exactly as filed (or note partial fixes) |
| R-04 | Flaky detection: suite repeated ≥3× (container), zero unexpected variation |

## Cycle amendment (2026-11-28, at report time)

Mobile-qa and regression-qa were not invoked as separate members this cycle (workflow decision
recorded in the handoffs). The substance of their cases was executed and counted honestly:

- **M-01**: static UI-surface inventory verified during report review — `frontend/ui_stub/ui.cpp`
  returns a zero-size UI asset table (no web UI); no mobile surface exists. The executable part
  (C++ frontend test suite in `frontend/tests/`) requires a C++ toolchain build → out of scope
  with the runtime bucket. **M-02**: out of scope as planned.
- **R-01/R-02/R-04**: executed by qa-manager as final verification at branch tip `22bf85b` via the
  committed runner (`docs/test-runner/automation-qa-container-suites.sh --repeat 3`): fresh clone,
  39 suite runs, 300 test executions, 297 passed / 3 not passed (the same single test, issue #5),
  0 skipped, zero flake variation, clone clean afterwards. **R-03**: executed by api-qa (A-01/A-02,
  issues #3/#4 reproduce unchanged) and automation-qa (issue #5, all runs).

## Done means

- All 20 planned cases attempted with a recorded outcome (pass / fail / blocked / out of scope).
- The 3 out-of-scope cases documented with the single physical requirement each.
- Every non-pass triaged with evidence; new genuine defects filed as GitHub issues (never fixed by
  the team).
- Progress file updated per member; machine results in `docs/test-reports/raw/`.
- Final consolidated report + `results.json` (schema v1, real counts only) delivered with a release
  recommendation.

## Environment rules (binding for every member)

- Primary execution: Linux container per `docs/test-environment.md`. Never install toolchains on
  the host. Never use port 4646 (no network services are needed at all this cycle).
- Test values only; no model downloads; conversion acquisition limited to the documented
  `pip download`/`install` of the two pinned wheels plus `gguf-py` from the pinned submodule.
- Keep `PYTHONDONTWRITEBYTECODE=1`; leave the checkout clean (`git status` unchanged by test runs).
- Candidates, if ever created, go outside the checkout and are cleaned up after the case.
- Nothing may be fixed in product code or tests: defects are GitHub issues on `Herbertph/redrock`.
