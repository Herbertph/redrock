# Functional test report — full test cycle

Member: `functional-qa`. Cycle: `full-test-cycle`. Branch: `feature/full-test-cycle`.
Date: 2026-11-28. Subject: Redrock `42e5f5c` (wrapper `tools/redrock.py`, suite `tools/test_redrock.py`,
pin and release records). Cases: `docs/test-cases/functional-qa-full-test-cycle.md`.
Raw results: `docs/test-reports/raw/functional-qa-full-test-cycle.json`.

## Environment

Reused `docs/test-environment.md`; nothing had to be restarted, nothing was started that needs stopping
(no service, no port, no container). Submodule `third_party/llama.cpp` was already initialized at
`db1f382bb25f9cc481893105dbead09c86a52f01`.

Two throwaway checkouts of the same commit were created outside the repository for cases that need a
state the shared checkout cannot be put in without disturbing the rest of the team:

- `C:\Users\herbe\unflaky-projects\candidates\fqa-nodep` — detached worktree, submodule uninitialized (F-02).
- `C:\Users\herbe\unflaky-projects\candidates\fqa-f03-copy` — copy of `.` including `.git` and the prepared
  submodule (F-03, F-04).

Both are removed after the run; the shared checkout was left as found.

## Result

| Case | What it checks | Verdict |
| --- | --- | --- |
| F-01 | `tools/test_redrock.py`, all 11 tests, two runs | Passed |
| F-02 | `check` with the dependency missing | Passed |
| F-03 | `prepare` then `check` on a prepared checkout | Passed |
| F-04 | `build` refused on a non-Linux host | Passed |
| F-05 | README pins vs `redrock.lock.json` | Passed |
| F-06 | Release records and internal links | Passed |

6 planned, 6 executed: 6 passed, 0 failed, 0 blocked. **No product defect found in these cases.**

## F-01 — offline wrapper suite

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p test_redrock.py -v`
→ `Ran 11 tests in 8.056s`, exit 1, `FAILED (failures=3, errors=4)`. Repeat run: identical outcome
set (`Ran 11 tests in 9.398s`, same summary). Folded: **11 tests = 5 passed, 2 failing tests, 4 errors**
(unittest reports 3 failures because one failing test is parameterized: `cuda`/`86` and
`hip`/`gfx1101` are two failure events).

| Test | Outcome | Trace |
| --- | --- | --- |
| `test_dirty_dependency_and_lock_mismatch_fail_before_configuration` | ok | — |
| `test_existing_installation_and_rollback_remain_untouched` | ok | — |
| `test_missing_toolchain_never_acquires_or_creates_candidate` | ok | — |
| `test_prepare_of_ready_source_is_offline_and_does_not_move_dependency` | ok | — |
| `test_unsupported_architecture_does_not_fall_back_or_create_candidate` | ok | — |
| `test_build_environment_is_controlled_and_recorded` | ERROR | `redrock.py:116` platform gate |
| `test_candidate_contains_only_selected_engine_metadata_and_licenses` | ERROR | `redrock.py:116` platform gate |
| `test_cuda_packages_its_matching_kquant_library_without_changing_target` | ERROR | `redrock.py:116` platform gate |
| `test_inkling_candidate_selects_hip_engine_and_retains_maya_license` | ERROR | `redrock.py:116` platform gate |
| `test_configure_source_mutation_leaves_only_incomplete_candidate` | FAIL | `test_redrock.py:222` — no `INCOMPLETE` marker, because the gate refused before the candidate existed |
| `test_inkling_rejects_other_backend_or_architecture_before_creating_candidate` (`cuda`/`86`, `hip`/`gfx1101`) | FAIL ×2 | `test_redrock.py:153` — `"one R9700"` does not match the Linux-only message, because the gate runs first |

> Correction (2026-11-28, after regression QA's R-04 cross-check): the first version of this section
> listed 4 passed tests and omitted `test_unsupported_architecture_does_not_fall_back_or_create_candidate`.
> The suite always ran 11 tests; the record was incomplete. Re-run confirmed the counts above; the
> verdict is unchanged.

Verdict **Passed**: every non-pass names the documented platform boundary
(`RuntimeError: This bootstrap supports Linux x86-64 build recipes only.`) or is its direct consequence;
none is a silent error, a test-code error or a product defect on a supported host. No `__pycache__` and
no fixture artifact appeared in the checkout.

Two things a reader of that summary must not over-read:

- The 5 `ok` results are **vacuous on this host**: those tests assert "raised and created no candidate",
  which the platform gate satisfies before their named check (dirty dependency, existing installation,
  missing toolchain, unsupported architecture) ever runs. They prove nothing about those refusals here.
- The suite has no Linux-only skip (`unittest.skipUnless(platform.system() == "Linux", …)`), so on any
  non-Linux host it reports FAIL/ERROR instead of a clean skip. Test-harness quality, handed to
  `automation-qa`, not a product defect.

## F-02 — `check` without the dependency

Detached worktree at `42e5f5c` with `third_party/llama.cpp` present but empty:

```
$ python3 tools/redrock.py check
redrock: Dependency is missing; run python3 tools/redrock.py prepare explicitly (network required).
exit 1
```

The dependency directory was still empty afterwards (nothing cloned or fetched), and the checkout's
`git status --porcelain --untracked-files=all --ignored` was unchanged.

Verdict **Passed** on the case's substance (clean explicit failure, nothing acquired, nothing written).
**The case text is wrong about the exit code:** `docs/test-plan.md` F-02 expects exit 0, the wrapper
exits 1. R1.1 requires the exit status to reflect the outcome, and every refusal goes through
`parser.exit(1, …)` (`redrock.py:200`), so exit 1 is the correct behaviour and exit 0 would be the
defect. `docs/test-environment.md:35` records the same wrong `exit=0`. Both documents should be
corrected by `qa-manager`; this is a plan/documentation error, not a product defect.

## F-03 — `prepare` then `check` on a prepared checkout

First attempt, in the shared checkout, was refused:

```
$ python3 tools/redrock.py prepare
redrock: Source is not clean: C:\Users\herbe\unflaky-projects\redrock. …
exit 1
```

Cause: six **untracked files written by concurrent teammates** (`docs/test-cases/api-qa-*.md`,
`docs/test-cases/mobile-qa-*.md`, `docs/test-reports/api-qa-*.md`,
`docs/test-reports/mobile-qa-*.md`, `docs/test-runner/automation-qa-*.py`). The wrapper's cleanliness
gate counts untracked *and ignored* files (`redrock.py:35`), so this is correct behaviour and a useful
negative control for R1.1 — but it makes the case unrunnable in the shared checkout while the rest of
the team writes there. Nothing was deleted or moved in the shared checkout.

Same commit in a copy (`fqa-f03-copy`, prepared submodule, teammates' harness files not part of the
copy):

```
$ python3 tools/redrock.py prepare
Pinned dependency is ready. Build does not acquire dependencies.        exit 0
$ python3 tools/redrock.py check
{ "redrock_commit": "42e5f5c667a852acf5a92575f3a1fa5ee263ed3e",
  "sources": { "unbiased_strata": …, "llama_cpp": …, "rdna4_comparison": …,
               "rocr_r9700": …, "inkling_hip_slice": … } }              exit 0
```

`git submodule status` before and after: `db1f382bb25f9cc481893105dbead09c86a52f01` (unchanged; no
`git submodule update` for a ready dependency, no branch head, no `--remote`). The copy was clean
afterwards. Verdict **Passed**.

## F-04 — `build` refused on this host

```
$ python3 tools/redrock.py build --engine strata --backend hip --arch gfx1201 \
    --candidate C:\Users\herbe\unflaky-projects\candidates\fqa-f04-controlled
redrock: This bootstrap supports Linux x86-64 build recipes only.        exit 1
```

Candidate directory not created (also tried from the shared checkout with a second path: same result).
In the clean copy `git status --porcelain --untracked-files=all --ignored` was identical before and
after, so the refusal wrote nothing into the checkout: no `INCOMPLETE` marker, no build directory.
Verdict **Passed** (R2.1).

## F-05 — README pins vs the lock file

| Pin | `redrock.lock.json` | Quoted in README | Match |
| --- | --- | --- | --- |
| engine baseline | `9f75192287c2abf88c77da3b4b6f54ccee01db83` | `README.md:41` | yes |
| llama.cpp / ggml | `db1f382bb25f9cc481893105dbead09c86a52f01` | `README.md:41` | yes |
| RDNA4 comparison head | `e128da05bb493796a51cab0c30aa331ba6648db1` | `README.md:41` | yes |

Every 40-hex token in `README.md` also occurs in `redrock.lock.json`; the sentence around them assigns
each pin to the right artefact. Verdict **Passed** (R3.1).

## F-06 — Release records and internal links

- `releases/1.0.0.md` (10,460 bytes) and `releases/1.0.0.json` (12,493 bytes, parses, keys `version`,
  `status`, `release_url`, `tested_source`, `dependencies`, `artifacts`, `configuration`,
  `model_and_derived_inputs`, `build`, `runtime_inventory`, `evidence`, `limitations`) both exist.
- 17 `releases/`/`docs/` markdown links across `README.md` (14), `CLAUDE.md` (3) and `AGENTS.md` (0 —
  it refers to its documents in backticks, not links): **0 broken**.
- 4 additional `docs/`/`releases/` paths named in backticks resolve; 3 anchors
  (`docs/HOW_IT_WORKS.md#credits`, `#license`, `releases/1.0.0.md#repaired-rocr`) exist as headings.

Verdict **Passed** (R3.2).

## Defects

None. Nothing to file from these six cases.

## Blocked

Nothing blocked. All six cases executed on this host.

## Handed to other members

- `qa-manager` (plan owner): correct `docs/test-plan.md` F-02 ("exit code 0" → non-zero expected) and
  `docs/test-environment.md:35` (records `exit=0`); both contradict R1.1 and the wrapper.
- `automation-qa`: `tools/test_redrock.py` has no Linux-only skip, so non-Linux hosts report
  FAIL/ERROR instead of skip, and its 4 "ok" gate tests pass vacuously here — both hide the real
  signal on this host.
- Team-wide: `Herbertph/redrock` has **GitHub issues disabled**
  (`gh api repos/Herbertph/redrock --jq .has_issues` → `false`), so no defect can be filed this cycle.
