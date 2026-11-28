# Regression test report — full test cycle (2026-11-28)

Member: `regression-qa`. Cycle: `full-test-cycle`. Branch: `feature/full-test-cycle`.
Subject: `f273425` (`Correct environment records: check exit code and folded suite counts`).
Cases: R-01 … R-04 from `docs/test-plan.md`. Raw results:
`docs/test-reports/raw/regression-qa-full-test-cycle.json` (39 suite runs, per-test outcomes,
flakiness analysis, cross-check).

## Environment

Reused `docs/test-environment.md`; nothing had to be started or restarted. No service, no port, no
container — this host runs the offline Python suites only (`docs/test-environment.md:14`; the repo has
no Dockerfile/compose file). Submodule `third_party/llama.cpp` was already at the pinned gitlink
`db1f382bb25f9cc481893105dbead09c86a52f01`; unchanged before and after. `python3` 3.12.10
(Git Bash), `PYTHONDONTWRITEBYTECODE=1`, cwd = checkout root, suite logs in
`%TEMP%\redrock-suite-logs\` (outside the checkout). Nothing to stop at the end.

Commands actually run:

```sh
python3 tools/redrock.py check                                  # twice, for R-03
python3 docs/test-runner/automation-qa-run-suites.py \
  --out docs/test-reports/raw/regression-qa-full-test-cycle.json \
  --logdir "$TEMP/redrock-suite-logs" --repeat 3                 # R-01 + R-02
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p test_redrock.py -v   # extra R-01 run
python3 tools/polystrata_names.py --check                        # D1 re-check
```

## Result

| Case | What it checks | Verdict |
| --- | --- | --- |
| R-01 | `test_redrock.py` run 3×, per-test outcomes diffed | **Passed** — identical in all 4 runs |
| R-02 | Every suite that passed in AU-01 re-run 3× | **Passed** — 8 green suites green 3/3 |
| R-03 | `redrock.py check` twice after prepare, idempotency | **Passed** — exit 0 twice, byte-identical |
| R-04 | All members' raw totals vs their report tables | **Failed** — one per-test total mismatch (functional-qa F-01, documentation) |

4 planned, 4 done: 3 passed, 1 failed, 0 blocked. **No product defect attributable to this round, and
no flaky test anywhere in the 39 runs.**

## R-01 — `test_redrock.py` 3×: Passed, no flakiness

Three harness runs plus one direct `unittest discover` run. Every run: `Ran 11 tests`,
**5 passed / 2 failed / 4 error**, exit 1, wall time 4.2–5.5 s.

| Test | Outcome (3/3 runs) |
| --- | --- |
| `test_dirty_dependency_and_lock_mismatch_fail_before_configuration` | ok |
| `test_existing_installation_and_rollback_remain_untouched` | ok |
| `test_missing_toolchain_never_acquires_or_creates_candidate` | ok |
| `test_prepare_of_ready_source_is_offline_and_does_not_move_dependency` | ok |
| `test_unsupported_architecture_does_not_fall_back_or_create_candidate` | ok |
| `test_build_environment_is_controlled_and_recorded` | ERROR — `redrock.py:116` Linux-only gate |
| `test_candidate_contains_only_selected_engine_metadata_and_licenses` | ERROR — same gate |
| `test_cuda_packages_its_matching_kquant_library_without_changing_target` | ERROR — same gate |
| `test_inkling_candidate_selects_hip_engine_and_retains_maya_license` | ERROR — same gate |
| `test_configure_source_mutation_leaves_only_incomplete_candidate` | FAIL — no `INCOMPLETE` marker, gate refused first |
| `test_inkling_rejects_other_backend_or_architecture_before_creating_candidate` (2 subtests) | FAIL — gate message instead of `one R9700` |

Counts are per test (subtests folded into their parent), so 3 failure entries = 2 failing tests. This
is the same platform boundary every earlier member documented, reproduced deterministically.

## R-02 — all 13 suites 3×: Passed, no flakiness

Method: each suite runs in its own process; the per-test `(id, outcome)` signature of run 1 is
compared with runs 2 and 3. A test whose outcome changed between runs would be reported as flaky.
**Result: 0 flaky tests, 0 timeouts, 0 harness errors, identical counts in all three runs of every
suite.**

| Suite | Tests | Passed | Failed | Error | Runs identical |
| --- | --- | --- | --- | --- | --- |
| test_bench_eviction.py | 14 | 14 | 0 | 0 | 3/3 |
| test_check_isa_guard.py | 9 | 9 | 0 | 0 | 3/3 |
| test_draft_vocab.py | 1 | 0 | 0 | 1 | 3/3 (blocked: `regex`) |
| test_glm_draft_fetch.py | 10 | 10 | 0 | 0 | 3/3 |
| test_iq_pack.py | 1 | 0 | 0 | 1 | 3/3 (blocked: `numpy`) |
| test_make_profile.py | 7 | 7 | 0 | 0 | 3/3 |
| test_make_profile_mix.py | 2 | 2 | 0 | 0 | 3/3 |
| test_polystrata_names.py | 2 | 1 | 1 | 0 | 3/3 (D1) |
| test_qualify_inkling.py | 4 | 3 | 0 | 1 | 3/3 (POSIX-only `os.killpg`) |
| test_redrock.py | 11 | 5 | 2 | 4 | 3/3 (platform gate) |
| test_source_nul_bytes.py | 2 | 2 | 0 | 0 | 3/3 |
| test_strata_inspect.py | 6 | 6 | 0 | 0 | 3/3 |
| test_tokenizer_plain_spans.py | 1 | 0 | 0 | 1 | 3/3 (blocked: `regex`) |
| **total per run** | **70** | **59** | **3** | **8** | 3/3 |

The regression totals equal the AU-01 totals exactly (70 / 59 / 3 / 8), so no suite drifted between
automation-qa's run and this one. The three dependency-blocked suites are deterministic import
errors, not flakes; the two POSIX/platform suites fail for the documented platform reason every time.

## R-03 — `check` idempotency: Passed

```
$ python3 tools/redrock.py check      # run 1: exit 0
$ python3 tools/redrock.py check      # run 2: exit 0
```

Stdout is byte-identical between the runs (`diff` empty): same `redrock_commit`
`f273425d1a1690eb8f5b3856b70be1bd94cf4cb3`, same five source records (`unbiased_strata`,
`llama_cpp`, `rdna4_comparison`, `rocr_r9700`, `inkling_hip_slice`), stderr empty both times.
`git status --porcelain --untracked-files=all --ignored` was empty after both runs: `check` writes
nothing and does not acquire anything. The submodule stayed at `db1f382b…`.

## R-04 — cross-check of every member's totals: Failed (one mismatch)

| Member | Raw JSON totals | Report table | Verdict |
| --- | --- | --- | --- |
| automation-qa | 3 planned / 3 done / 2 passed / 1 failed / 0 blocked; 70 tests, 59 passed, 3 failed, 8 error | AU-01 Passed, AU-02 Failed, AU-03 Passed; same 70/59/3/8 in the per-suite table | **consistent** — and re-verified by my 39 runs |
| functional-qa | 6/6/6/0/0 | 6 cases, 6 passed / 0 failed / 0 blocked | case totals consistent; **F-01 per-test totals wrong** |
| api-qa | 4/4/2/1/1 | 4 cases, 2 passed / 1 failed / 1 blocked (A-01 F, A-02 P, A-03 P, A-04 B) | **consistent** |
| mobile-qa | 4/4/3/0/1 | 4 cases, 3 passed / 0 failed / 1 blocked (M-01..M-04 P,P,P,B) | **consistent** |
| all four progress files | `progress/*.json` | matching report totals | **consistent** |

### The mismatch (owner: functional-qa, documentation only)

`docs/test-reports/functional-qa-full-test-cycle.md` §F-01 (and the same claim in
`raw/functional-qa-full-test-cycle.json` → `cases[F-01].per_test.ok`) reports **4 ok** tests and lists
10 tests. The suite has 11 tests and **5 pass**. The omitted test is
`test_redrock.CandidateTests.test_unsupported_architecture_does_not_fall_back_or_create_candidate`.

`docs/test-environment.md:28` records the correct figures (`5 passed, 2 failed, 4 errors`), so the
functional report is the outlier — it agrees that "raw unittest shows 3 failure entries for 2 failing
tests" but forgets that the fifth `ok` line exists. Consequence: none for the F-01 verdict (still
Passed; every non-pass is still the platform gate) and none for the product. It is a factual error in
a QA deliverable that will be quoted in the cycle report, so it must be corrected before delivery.

Secondary note, not a mismatch: the plan matrix defines a single mobile case (M-01), while
mobile-qa reports M-01…M-04. The four cases are internally consistent between raw JSON and report;
the plan was simply not updated. No action needed beyond awareness.

## Flakiness summary

- 39 suite runs, 13 suites, 3 repeats: **no flaky test**. Every suite reproduced its per-test outcome
  set exactly.
- `test_redrock.py` additionally ran a fourth time directly: same 5/2/4 pattern.
- Wall times are stable (max 5.5 s for `test_redrock.py`, all others < 1 s), so no timeout risk at the
  harness's 900 s limit.

## Defects

No **new product defect** was found by R-01…R-04. Existing, still-open findings reproduced or
unchanged (none filed — GitHub issues are disabled on `Herbertph/redrock`, HTTP 410, and this round
was instructed to file none):

- **D1 (automation-qa raw, product naming gate)** — reproduced in all 3 runs:
  `test_polystrata_names.Names.test_nothing_is_left_to_rename` fails. On this commit
  `python3 tools/polystrata_names.py --check` prints **`12 files would change`**, exit 1 (automation-qa
  recorded 10 at its commit). The two extra entries are QA documents written after that run —
  `docs/test-plan.md` and `docs/test-reports/automation-qa-full-test-cycle.md` — so the count grows as
  the cycle's own documentation lands; the 10 pre-existing entries are unchanged.
  Owner: maintainer. Do not edit the test.
- **DEF-01 / DEF-02 (api-qa, `docs/BACKENDS.md`)** — documentation defects; not in this round's scope,
  untouched, still unfiled.

QA-process finding this round: **R-D1**, the functional-qa F-01 count error described above
(owner: qa-manager / functional-qa). Not a product defect and not a test-code defect, so it does not
go to automation-qa.

## Not done / limits

- Engine build, GPU qualification, runtime protocol and serving remain Blocked-by-platform (Windows,
  no toolchain, no GPU); this round does not change that and re-confirms only the offline surface.
- `test_draft_vocab`, `test_iq_pack`, `test_tokenizer_plain_spans` still cannot execute here
  (`regex`/`numpy` pinned for CPython 3.11 Linux). Installing them would break the cycle's rules.
- Checkout left clean apart from this member's deliberate `docs/test-reports/` additions; no
  `__pycache__`/`*.pyc` outside `third_party/`; submodule still `db1f382b…`.
