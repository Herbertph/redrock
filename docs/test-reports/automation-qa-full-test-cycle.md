# Automation QA — full test cycle (2026-11-28)

Member: `automation-qa`. Branch: `feature/full-test-cycle`. Plan cases: AU-01, AU-02, AU-03
(`docs/test-plan.md`). Machine-readable results: `docs/test-reports/raw/automation-qa-full-test-cycle.json`.

## What was built

- `docs/test-runner/automation-qa-run-suites.py` — runs every `tools/test_*.py` suite in its own
  process, writes one verbose unittest log per suite outside the checkout, and emits one JSON
  document with per-test outcomes (`--repeat N` for flakiness runs, `--suite <file>` to select).
- `docs/test-runner/automation-qa-suite-result.py` — the per-suite runner: discovers one pattern,
  streams verbose unittest output to stderr (the evidence log) and prints a structured JSON result
  on stdout. Subtests are folded into their parent test, so a test with two failing subtests counts
  as one failing test.

No product code, test file or fixture of the project was changed.

## Environment actually used

Windows 11 + Git Bash, `python3` 3.12.10, checkout `C:/Users/herbe/unflaky-projects/redrock`,
submodule `third_party/llama.cpp` at the pinned gitlink
`db1f382bb25f9cc481893105dbead09c86a52f01`. No toolchain, no GPU, no Docker (see
`docs/test-environment.md`). Every run: `PYTHONDONTWRITEBYTECODE=1`, cwd = checkout root,
logs and fixtures outside the checkout. No daemons started, nothing to stop.

Reproduce:

```sh
python3 docs/test-runner/automation-qa-run-suites.py \
  --out "$TEMP/automation-qa-suites.json" --logdir "$TEMP/redrock-suite-logs"
```

## AU-01 — all 13 suites, executed individually: Passed

| Suite | Tests | Passed | Failed | Error | Note |
| --- | --- | --- | --- | --- | --- |
| test_bench_eviction.py | 14 | 14 | 0 | 0 | |
| test_check_isa_guard.py | 9 | 9 | 0 | 0 | |
| test_draft_vocab.py | 1 | 0 | 0 | 1 | blocked: `regex` not installed |
| test_glm_draft_fetch.py | 10 | 10 | 0 | 0 | |
| test_iq_pack.py | 1 | 0 | 0 | 1 | blocked: `numpy` not installed |
| test_make_profile.py | 7 | 7 | 0 | 0 | |
| test_make_profile_mix.py | 2 | 2 | 0 | 0 | |
| test_polystrata_names.py | 2 | 1 | 1 | 0 | **defect D1** |
| test_qualify_inkling.py | 4 | 3 | 0 | 1 | platform: `os.killpg` is POSIX-only |
| test_redrock.py | 11 | 5 | 2 | 4 | platform: Linux-only refusal |
| test_source_nul_bytes.py | 2 | 2 | 0 | 0 | |
| test_strata_inspect.py | 6 | 6 | 0 | 0 | |
| test_tokenizer_plain_spans.py | 1 | 0 | 0 | 1 | blocked: `regex` not installed |
| **total** | **70** | **59** | **3** | **8** | 0 skipped |

Note for the record: `test_redrock.py` reports 3 failure entries but only 2 failing tests —
`test_inkling_rejects_other_backend_or_architecture_before_creating_candidate` runs two subtests
that both fail. `docs/test-environment.md` earlier summarised this suite as "4 ok / 4 ERROR +
3 FAIL"; the parsed run is 5 passed / 4 error / 2 failed tests (records of the same 11 tests).

## AU-02 — triage of every non-passing test: Failed (one genuine defect)

11 non-passing tests, each classified with file:line evidence (full text in the raw JSON):

- **7 platform-gate (expected on this host).**
  `test_redrock.py` 6: the four `CandidateTests` errors and the two failures all come from
  `tools/redrock.py:116` ("This bootstrap supports Linux x86-64 build recipes only") firing before
  any candidate exists. `test_configure_source_mutation_leaves_only_incomplete_candidate`
  (`tools/test_redrock.py:222`) asserts an `INCOMPLETE` marker that the refusal never creates —
  which is exactly requirement R2.1 ("refused before any directory is created").
  `test_qualify_inkling.py` 1: `tools/qualify_inkling.py:142` calls `os.killpg`, absent on Windows;
  the suite has no `skipUnless(os.name == "posix")` guard.
- **3 blocked by absent dependency pins.** `test_draft_vocab`, `test_tokenizer_plain_spans`
  (`No module named 'regex'`, `tools/strata_tokenizer.py:24`) and `test_iq_pack`
  (`No module named 'numpy'`, `tools/test_iq_pack.py:12`). `tools/requirements.txt` pins
  `numpy==2.3.4` and `regex==2025.11.3` **with hashes for CPython 3.11 Linux x86-64 only**, and the
  cycle rules forbid installing packages, so these three suites cannot execute here.
- **1 genuine defect (D1).**

### D1 — `test_polystrata_names::test_nothing_is_left_to_rename` fails

`python3 tools/polystrata_names.py --check` prints `10 files would change` and exits 1
(`11` including this cycle's `docs/test-plan.md`); the test (`tools/test_polystrata_names.py:34`)
expects 0. Reproduced on a pristine `git archive main` snapshot, so the 9 pre-existing entries are
not caused by this branch. Files and first offending lines: `README.md:5,108,114`, `PLAN.md:148,182`,
`SPEC.md:4,17`, `UPSTREAM.md:235,239`, `docs/BACKENDS.md:851`, `docs/DEEPSEEK41.md:6,166`,
`docs/HY4.md:15,46,94`, `docs/MEMORY_LAYOUT.md:5`, `docs/MODEL-FILES.md:13`,
`tools/dsv41/pack_gguf.py:2,49`, `CLAUDE.md:8`.

Suggested resolution (owner: maintainer): run `python3 tools/polystrata_names.py` and review the
diff, or add the intended upstream references to `KEEP` in `tools/polystrata_names.py`. Automation QA
did not touch it.

**Blocker:** the defect could not be filed as a GitHub issue —
`gh api -X POST repos/Herbertph/redrock/issues` returns **HTTP 410 "Issues has been disabled in this
repository."** Herbert/QA Manager must enable issues on `Herbertph/redrock` (or say where the defect
should be recorded) before D1 can be tracked. Ready-to-paste issue body:

> **Title:** `test_polystrata_names::test_nothing_is_left_to_rename fails: 10 tracked files still contain a bare "Strata"`
>
> **Summary:** `python3 -m unittest discover -s tools -p test_polystrata_names.py` fails
> (`tools/test_polystrata_names.py:34`, `AssertionError: 1 != 0`). `python3 tools/polystrata_names.py --check`
> lists `README.md`, `PLAN.md`, `SPEC.md`, `UPSTREAM.md`, `CLAUDE.md`, `docs/DEEPSEEK41.md`,
> `docs/HY4.md`, `docs/MEMORY_LAYOUT.md`, `docs/MODEL-FILES.md`, `tools/dsv41/pack_gguf.py` (+ the QA
> plan doc). Nine of them are present on `main` (12489ff), so this is not a branch regression.
>
> **Evidence:**
> - `python3 tools/polystrata_names.py --check` → `10 files would change`, exit 1.
> - First occurrences: `README.md:5` ("Strata-family"), `docs/HY4.md:94` (`| Strata |` table header),
>   `docs/MEMORY_LAYOUT.md:5` (image alt text), `tools/dsv41/pack_gguf.py:2,49`, `PLAN.md:148,182`.
> - Windows 11, Python 3.12.10, no toolchain needed for this suite.
>
> **Fix options:** apply `tools/polystrata_names.py` and review the diff, or extend `KEEP` for the
> upstream references that must stay ("Strata-family", HY4 comparison headers, the memory-layout image alt).
>
> **Do not:** change or delete the test — it encodes the project's naming gate.

## AU-03 — runs leave the checkout clean: Passed

`git status --porcelain` is identical before and after all runs (`?? docs/test-runner/` only, until
committed); no `__pycache__`/`*.pyc` outside `third_party/`; `git submodule status` still
`db1f382bb25f9cc481893105dbead09c86a52f01`; suite fixtures use `%TEMP%`, logs are written outside
the checkout.

## Verdict input for QA Manager

- Wrapper/build orchestration (`test_redrock.py`) behaves exactly as the platform boundary predicts:
  every non-pass is the Linux-only refusal, no unexplained error.
- Suites that can run here: 8 of 13 green (59 of 70 tests pass).
- One real defect (D1, documentation/naming gate) with no issue number yet because the repository
  has GitHub issues disabled.
- 3 suites and every GPU/toolchain case stay Blocked-by-platform for this host.
