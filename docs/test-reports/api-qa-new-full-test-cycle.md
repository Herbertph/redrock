# API / integration test report — new full test cycle (`new-full-test-cycle`)

Author: api-qa, 2026-11-28. Subject: Redrock `main` @ `12489ff`, branch
`feature/new-full-test-cycle`. Cases and expectations: `docs/test-cases/api-qa-new-full-test-cycle.md`;
plan: `docs/test-plan.md` A-01…A-05. Environment: `docs/test-environment.md` recipe (Docker Desktop
29.0.1, image `python:3.11-slim`, temp clone `C:/Users/herbe/AppData/Local/Temp/opencode/redrock-api-qa-clone`).

## Summary

| Case | What | Result |
| --- | --- | --- |
| A-01 | Protocol documentation completeness (retest #3) | **FAIL** — #3 reproduces unchanged |
| A-02 | Inherited dead-surface audit (retest #4) | **FAIL** — #4 reproduces unchanged |
| A-03 | Serving-boundary cross-check | **PASS** |
| A-04 | `tools/qualify_inkling.py` offline contract | **PASS** |
| A-05 | Runtime token-protocol execution | **OUT OF SCOPE** (GPU + toolchain) |

New defects filed this case set: **none** — both failures are the already-open issues #3 and #4,
confirmed against `main`/`12489ff` with the evidence below. Machine results:
`docs/test-reports/raw/api-qa-new-full-test-cycle.json`.

## A-01 — `docs/BACKENDS.md` protocol completeness (issue #3) — FAIL

Citations checked: `README.md:72,74`; `frontend/engine.hpp:4,56-67,111-113,148,178,196,219-225,358-361`;
`frontend/tests/fake-engine.py:2-13`; `UPSTREAM.md:64,137`; the complete protocol statement is
`PLAN.md:21-31`.

Whole-word occurrence counts in `docs/BACKENDS.md` (2,009 lines):

| Present | Count | Absent (expected by the citations) |
| --- | ---: | --- |
| `GEN` | 1 | `BGEN`, `BSTOP`, `BYIELD`, `STOP`, `QUIT`, `SAVE`, `RESTORE` |
| `GENI` | 1 | `INFO`, `READY`, `PP`, `RESUME`, `REUSED`, `ERR`, `FATAL` |
| `T` | 1 | `VRAM` as a command (96 occurrences, all prose about video memory; `VRAM [` → 0) |
| `DONE` | 1 | — |

- `grep -in "error\|cancel" docs/BACKENDS.md` → 0 matches, although `README.md:72` says the page
  describes "errors and cancellation".
- `grep -n "PLAN.md" docs/BACKENDS.md` → 0 matches: the page does not point at the one complete
  protocol statement.
- The four present verbs occur in one prose paragraph at lines 127–128 ("`GEN` with token ids goes in,
  `T` lines … and a `DONE` line with timings come out") without fields, without `READY`, and without
  the `strata-poly` `SAVE`/`RESTORE` caveat.

Verdict: the page is still incomplete in exactly the way issue #3 describes; #3 stays OPEN.
(README's own sentence describing the page is part of the same defect.)

## A-02 — Inherited dead surfaces (issue #4) — FAIL

- `setup.sh`, `setup.py`, `START-HERE.bat`, `polystrata.py`, `serve/` — all absent from the tree.
- `grep -rn '"/api/' frontend/` → 0 matches; no `/api/models*` route exists.
- The page still recommends them: `setup.sh` ×8 (lines 36, 40, 44, 48, 52, 90, 103, 108),
  `setup.py` ×4 (90, 216 and around), `START-HERE.bat` ×1 (90), `polystrata.py` ×5 (247, 251, 299,
  1002, 1941), `/api/models` ×4 (273–276), `serve/models.py` ×1 (216) — 23 references to six
  nonexistent paths in total.
- `grep -in "inherited\|upstream" docs/BACKENDS.md` → 0 matches: no inherited-upstream notice, so a
  reader is still sent to commands that fail immediately.

Verdict: issue #4 reproduces unchanged; #4 stays OPEN.

## A-03 — Serving boundary — PASS

1. "Not `llama-server`, lines over stdin/stdout": `docs/BACKENDS.md:123-137` describes a child process
   exchanging `GEN`/`GENI` in and `T`/`DONE` out; `frontend/engine.hpp` implements exactly that. Consistent.
2. Adapter not built or installed by the wrapper: `tools/redrock.py:88` passes `STRATA_FRONTEND=OFF`,
   `STRATA_BUILD_TESTS=OFF`, `STRATA_BUILD_DSV41=OFF`; packaging (`tools/redrock.py:145-175`) copies only
   the engine binary (plus `libstrata_kq.so` for CUDA), licenses and `README.md`/`UPSTREAM.md` (Inkling:
   also its two guides/inputs). `CMakeLists.txt:2269` defaults `STRATA_FRONTEND` ON, so the wrapper's OFF
   is what excludes the adapter — the README claim holds for the wrapper.
3. `docs/BACKENDS.md` retained as the protocol reference: file present, linked from `README.md:72` and
   from `UPSTREAM.md:64,137`.
4. `tools/qualify_inkling.py` scope: no download/acquisition code, only `http://127.0.0.1:<ephemeral>`;
   output verdict is `functional_probe_passed_not_numerically_qualified`. Claim holds (executed in A-04).

Residual inaccuracy: `README.md:72` says the retained page describes `READY`, … "errors and
cancellation" — it does not. That is A-01/issue #3, not a separate defect.

## A-04 — `tools/qualify_inkling.py` offline contract — PASS

Static review (299 lines): requires `--candidate --adapter --model --manifest --output --device --pci
--runtime-library-path --attended`; verifies candidate `build.json` identity, engine SHA-256, model size
and SHA-256 against an immutable manifest, refuses `INCOMPLETE`, refuses a non-AMD/non-R9700 PCI device
and an ordinal instead of a ROCr UUID, refuses an existing output path, records `status: incomplete`
until the end and writes `evidence.json` in a `finally` block. The only URL built is
`http://127.0.0.1:{port}` for the adapter it starts itself. No acquisition path exists.

Container runs (mount of the temp clone at `/workspace`, `PYTHONDONTWRITEBYTECODE=1`):

| Command | Exit | Output |
| --- | ---: | --- |
| `python tools/qualify_inkling.py --help` | 0 | usage lists all nine required options |
| `python tools/qualify_inkling.py` | 2 | "the following arguments are required: --candidate, …" |
| … without `--attended` | 2 | "the following arguments are required: --attended" |
| valid manifest, missing candidate metadata | 1 | `qualification stopped: [Errno 2] No such file or directory: '/tmp/c1/runtime/share/redrock/build.json'` |
| candidate with `INCOMPLETE` marker | 1 | `qualification stopped: candidate is incomplete` |
| `python -m unittest discover -s tools -p test_qualify_inkling.py -v` | 0 | `Ran 4 tests … OK` (identity/INCOMPLETE gate; process-group stop; uncached-prompt rate maths; streamed text/tool fragments and tool-result continuation) |

The clone's `git status` was unchanged after the runs (the container only wrote under `/tmp`).

## A-05 — Runtime token-protocol execution — OUT OF SCOPE

Executing `GEN`/`GENI`/`STOP`/`QUIT` against a real `strata`/`strata-poly` engine needs a real model and
a GPU. Hardware required: a Linux x86-64 host with a ROCm (HIP) or CUDA toolchain and an R9700-class GPU.
Not achievable with Docker on this Windows host; counted as out of scope, not blocked.

## Notes for the next members

- Both failures are pre-existing open issues (#3, #4), retested on `main`/`12489ff`, not regressions of
  this cycle. Issue #5 (rename test) is out of my scope and is covered by regression-qa.
- Container recipe worked as written; no services or ports were started, nothing was left running.
- Checkout state: only `docs/test-cases/` and my report/raw/progress files are added by me.
