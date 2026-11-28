# Test report — full test cycle (2026-11-28)

Cycle: `full-test-cycle` · Branch: `feature/full-test-cycle` (pushed, unmerged; PRs #1 open)
Subject: Redrock `main` @ `12489ff` (wrapper/gates tested at QA branch heads `7d96c9b`/`38730bf`)
Plan: `docs/test-plan.md` · Requirements: `docs/test-requirements.md` · Environment: `docs/test-environment.md`

## Verdict: GO WITH RESERVATIONS

The offline, executable surface of Redrock is healthy: the wrapper's gates are deterministic,
pin-honoring and idempotent, and 59 of 70 suite tests pass with zero flakiness across 39 runs.
Every non-pass is explained: 9 are the wrapper's deliberate Linux-only platform gate plus POSIX-only
APIs (expected on this Windows host), 3 are missing optional Python dependencies, 1 is a genuine
broken test on `main` (D1), and the only product-code finding is documentation: `docs/BACKENDS.md`
misdescribes both the token protocol and the shipped surface.

**Reservations:**
1. **Zero runtime coverage of the engine.** No compilation, no serving, no GPU qualification could
   execute on this host (Linux x86-64 + ROCm/CUDA + R9700 required). This cycle says nothing about
   release 1.0.0's runtime claims; it validates packaging, gates, pins and docs only.
2. **Two documentation defects mislead integrators** (DEF-01, DEF-02 below) — README invites direct
   token-protocol integration via a page that cannot support it.
3. **One broken test on `main`** (D1) fails on a clean checkout.
4. **No defect could be filed**: GitHub issues are disabled on `Herbertph/redrock` (API 410). All
   defect drafts are preserved in the members' reports and need issues enabled to be filed.

## Totals

| Member | Planned | Done | Passed | Failed | Blocked |
| --- | ---: | ---: | ---: | ---: | ---: |
| functional-qa (F-01…F-06) | 6 | 6 | 6 | 0 | 0 |
| api-qa (A-01…A-04) | 4 | 4 | 2 | 1 | 1 |
| mobile-qa (M-01…M-04) | 4 | 4 | 3 | 0 | 1 |
| automation-qa (AU-01…AU-03) | 3 | 3 | 2 | 1 | 0 |
| regression-qa (R-01…R-04) | 4 | 4 | 3 | 1 | 0 |
| **Cycle** | **21** | **21** | **16** | **3** | **2** |

Coverage: 21/21 planned cases attempted; 19/21 executed to a definitive outcome (**90%**). The 2
blocked cases are platform-blocked with evidence below. All 3 failed cases are QA/documentation
findings, not product-code failures at runtime.

Per-member machine results: `raw/<member>-full-test-cycle.json`; progress counters in
`progress/<member>.json`.

## Suite-level results (offline, this host)

13 `tools/test_*.py` suites, 70 tests per run: **59 passed / 3 failed / 8 errors / 0 skipped**,
identical across 39 runs (3× each suite plus direct `unittest` runs) — **no flaky test**.

Triage of the 11 non-passing tests (full evidence in the automation and regression reports):

| Non-pass | Count | Classification |
| --- | ---: | --- |
| `test_redrock.py` build-path tests | 6 | Expected platform gate: `redrock.py:116` refuses non-Linux before any candidate work (`RuntimeError: This bootstrap supports Linux x86-64 build recipes only.`); 2 failures are subtests of the same inkling-rejection test |
| `test_qualify_inkling.py` | 1 | POSIX-only `os.killpg` in test setup — platform-dependent test |
| `test_draft_vocab.py`, `test_tokenizer_plain_spans.py`, `test_iq_pack.py` | 3 | Missing optional deps (`regex`, `numpy`); conversion pins are CPython 3.11 Linux-only, out of scope on this host |
| `test_polystrata_names.py::test_nothing_is_left_to_rename` | 1 | **Genuine defect D1** — fails on a clean checkout of `main` |

Gates exercised on this host: `check` fails clean (exit 1, explicit instruction) when the dependency
is missing; `prepare` initializes `third_party/llama.cpp` at exactly the pinned gitlink
`db1f382…` (no `--remote`, no branch head) and its cleanliness gate correctly refuses untracked
files; `check` after prepare passes offline, twice, byte-identical (idempotent); `build` refuses
this platform before creating anything.

## Defects found (none fileable — issues are disabled on the repository)

| ID | Where | Severity | Summary | Draft |
| --- | --- | --- | --- | --- |
| DEF-01 | `docs/BACKENDS.md` | Major (docs) | The page documents only 3 of the 12 protocol verbs (`GEN`, `GENI`, `T`, `DONE`) that `README.md:72`, `frontend/engine.hpp:4`, `frontend/tests/fake-engine.py:2` and `UPSTREAM.md` cite it for; `READY`, `STOP`, `QUIT`, `SAVE`, `RESTORE`, `VRAM`, `PP`, `ERR`, `FATAL`, `INFO`, `RESUME`, `REUSED` are absent — an integrator cannot implement the handshake or cancellation from this page | api-qa report §DEF-01 |
| DEF-02 | `docs/BACKENDS.md` | Major (docs) | Documents a nonexistent install/CLI/model surface (`./setup.sh`, `START-HERE.bat`, `polystrata.py --list-models`, `GET/POST /api/models*`) retired in v1 per `PLAN.md` §3, with no "inherited upstream" notice — users run dead commands | api-qa report §DEF-02 |
| D1 | `tools/test_polystrata_names.py` | Minor (test) | `test_nothing_is_left_to_rename` fails on a clean checkout: 12 files still need renaming (10 pre-existing on `main` + 2 QA docs added this cycle); `python3 tools/polystrata_names.py --check` reproduces | automation report §AU-02 |

Resolved during the cycle (not open defects): the R-04 count mismatch in the functional report was
corrected by functional-qa in `38730bf`; my environment-doc exit-code probe error was corrected in
`f273425`.

## Blocked cases (what was tried, the one thing needed)

- **A-04 — runtime token-protocol execution.** Tried: static review done (A-01…A-03), build attempt
  refused by the platform gate, no engine binary exists on this host. Needed: a Linux x86-64 machine
  with ROCm or CUDA toolchain and the target GPU to build a candidate and run the protocol.
- **M-04 — `sycl/serve/web/` browser assets.** Tried: static review completed (assets patch the
  removed upstream web app; inert in this tree); runtime attempt failed with
  `ModuleNotFoundError: No module named 'serve'` because the host script requires the upstream serve
  package that Redrock drops. Needed: an upstream-provisioned environment if anyone ever wants to
  exercise the removed web app; for Redrock the correct status is "inert inherited asset".

## Out of scope (confirmed by evidence, not skipped)

- Engine compilation, numerical parity, MTP, serving, GPU qualification on R9700/RX 7700 XT/A3000 —
  Linux + vendor toolkit + actual device required (`docs/test-environment.md`).
- Model/pack acquisition and conversion — authorized model inputs required; wheels pinned to
  CPython 3.11 Linux glibc.
- Mobile/UI product surface — none ships: 1,376 tracked files contain exactly 2 UI-like assets, both
  in the inert `sycl/serve/web/` pair; UI build flags forced OFF; empty UI asset table.

## Action items for the client

1. Enable GitHub issues on `Herbertph/redrock` (Settings → General → Features → Issues) so DEF-01,
   DEF-02 and D1 can be filed; drafts are ready in the members' reports.
2. Fix `docs/BACKENDS.md`: either restore the full protocol reference or point at `PLAN.md` §1 and
   mark the retired surface as inherited upstream documentation.
3. Fix or retire `test_polystrata_names.py::test_nothing_is_left_to_rename` (D1) so the documented
   check command passes on a clean checkout.
4. For any runtime claim re-verification (1.0.0 or later), provision a Linux x86-64 qualification
   machine with the vendor toolkit and GPU — this cycle's GO WITH RESERVATIONS does not cover
   runtime behavior.

## Cleanup

Nothing to stop: no service, port, container or daemon was started by any team member this cycle
(`docs/test-environment.md` has the full record). Suite logs and fixtures live outside the checkout.
