# API / integration test cases — new full test cycle (`new-full-test-cycle`)

Author: api-qa, 2026-11-28. Subject: Redrock `main` @ `12489ff` on branch
`feature/new-full-test-cycle`. Cases A-01…A-05 from `docs/test-plan.md`; requirements from
`docs/test-requirements.md` (RQ-3.1, RQ-3.2, RQ-3.3, RQ-6.1). All checks are offline and static
unless a case names the Linux container; the proven recipe in `docs/test-environment.md` is used
for executable checks (temp clone `redrock-api-qa-clone`, image `python:3.11-slim`).

Environment for every case: checkout at `C:\Users\herbe\.unflaky\worktrees\redrock\new-full-test-cycle`,
`git status --short` empty before and after the case. No port is opened except a container-local
`127.0.0.1:<ephemeral>` inside the disposable container used by A-04's unit tests.

## A-01 — Protocol documentation completeness (retest of issue #3)

- Requirement: RQ-3.1. The page `docs/BACKENDS.md` must document every protocol verb that
  `README.md`, `frontend/engine.hpp`, `frontend/tests/fake-engine.py` and `UPSTREAM.md` cite it for.
- Preconditions: clean checkout of `main`/`12489ff`; no network; no GPU.
- Steps:
  1. Read the citations: `README.md:72,74`; `frontend/engine.hpp:4,56-67,111-113,148,178,196,219-225,358-361`;
     `frontend/tests/fake-engine.py:2-13`; `UPSTREAM.md:64,137`; the full protocol statement in `PLAN.md:21-31`.
  2. For each command (`GEN`, `GENI`, `BGEN`, `BSTOP`, `BYIELD`, `STOP`, `QUIT`, `SAVE`, `RESTORE`, `VRAM`)
     and response (`INFO`, `READY`, `T`, `PP`, `RESUME`, `REUSED`, `DONE`, `ERR`, `FATAL`), count
     whole-word occurrences in `docs/BACKENDS.md` (`grep -cw <token>`).
  3. Check whether the page describes the fields of the cited verbs (DONE timings, ERR text, READY
     context/`stop`, PP/RESUME/REUSED counters), errors and cancellation, and which engine implements
     what (e.g. `strata-poly` has no `SAVE`/`RESTORE`).
  4. Check whether the page points a reader at a complete protocol statement.
- Expected: every cited verb appears with its fields, in a section a reader can implement from;
  `strata-poly`'s `SAVE`/`RESTORE` gap is stated; errors and cancellation are described.
- Result: **FAIL** — see `docs/test-reports/api-qa-new-full-test-cycle.md` §A-01. Issue #3 reproduces
  unchanged on `main`: only `GEN` (1), `GENI` (1), `T` (1), `DONE` (1) occur; 15 of 19 verbs are absent;
  the page has no "errors"/"cancel" text and no pointer to `PLAN.md`.

## A-02 — Inherited dead-surface audit (retest of issue #4)

- Requirement: RQ-3.2. Retired inherited surfaces (`setup.sh`, `START-HERE.bat`,
  `polystrata.py --list-models`, `GET/POST /api/models*`) must be absent from the supported workflow,
  or the page must be clearly marked as inherited upstream history.
- Preconditions: clean checkout of `main`/`12489ff`.
- Steps:
  1. `ls setup.sh setup.py START-HERE.bat polystrata.py serve` — record presence/absence.
  2. `grep -rn '"/api/' frontend/` — do any `/api/` routes exist?
  3. `grep -n "setup.sh\|START-HERE\|polystrata.py\|/api/models" docs/BACKENDS.md` — which dead
     commands/routes are still recommended?
  4. `grep -in "inherited" docs/BACKENDS.md` — is there an "inherited upstream, not Redrock" notice?
  5. Cross-check with `PLAN.md` §3 (web UI and model load/unload dropped in v1) and `README.md`
     §Serving (inherited documents are historical, not the workflow).
- Expected: a reader of the page is not sent to commands/routes that do not exist, or the page says
  plainly that it is inherited upstream documentation.
- Result: **FAIL** — issue #4 reproduces unchanged: all five paths absent, no `/api/` route, nine
  dead-command/route references remain in the page, no inherited-content notice.

## A-03 — Serving-boundary cross-check

- Requirement: RQ-3.3. README §Serving claims must match the repository.
- Preconditions: clean checkout of `main`/`12489ff`.
- Steps:
  1. README: "the engines are not `llama-server`; they exchange lines over stdin/stdout" — compare with
     `docs/BACKENDS.md` §How a backend works and `frontend/engine.hpp`.
  2. README: the adapter `unbiased-strata` "is not built or installed by the engine-only wrapper" —
     inspect `tools/redrock.py` configure flags (`STRATA_FRONTEND`) and the packaging list
     (`tools/redrock.py:145-175`); inspect `CMakeLists.txt` default.
  3. README: `docs/BACKENDS.md` is retained as the protocol reference — file exists and is linked.
  4. README: `tools/qualify_inkling.py` "does not download models or confer numerical qualification" —
     inspect the script for network/download paths and for its output verdict (A-04 executes it).
- Expected: all four claims hold; no wrapper-installed adapter, no acquisition, no qualification claim.
- Result: **PASS** for the three boundary claims. Note: the same README paragraph's description of what
  `docs/BACKENDS.md` contains (line 72) is inaccurate — that belongs to A-01/issue #3.

## A-04 — `tools/qualify_inkling.py` offline contract

- Requirement: RQ-3.3 (probe scope) plus RQ-6.1 boundary; executable part must run in the container.
- Preconditions: Linux container per `docs/test-environment.md` (temp clone
  `redrock-api-qa-clone`, `python:3.11-slim`); no GPU, no model files, no network.
- Steps:
  1. Static review: argument surface, file access, network destinations, refusal paths, output verdict,
     whether any acquisition or activation is possible.
  2. `python tools/qualify_inkling.py --help` → exit 0, documents all required arguments.
  3. No arguments and `--attended` omitted → argparse refuses (exit 2) naming the missing options.
  4. Valid manifest + nonexistent candidate metadata → clean exit 1 message, no traceback, no download.
  5. Candidate carrying `INCOMPLETE` → exit 1 "candidate is incomplete", engine never started.
  6. `python -m unittest discover -s tools -p test_qualify_inkling.py -v` → all tests pass.
  7. `git status --short` on the clone unchanged after the runs.
- Expected: offline, explicit, fail-closed; no acquisition; Linux-only hardware steps reachable only
  with a real candidate; unit suite green.
- Result: **PASS** — 4/4 probe tests pass in the container; CLI contract and refusal paths as expected;
  only destination is `http://127.0.0.1:<ephemeral>`; the recorded verdict is
  `functional_probe_passed_not_numerically_qualified`; clone stayed clean.

## A-05 — Runtime token-protocol execution against a real engine

- Requirement: RQ-6.1. Needs a real engine running `--serve` against a real model on ROCm/CUDA.
- Preconditions: none achievable on this host.
- Result: **OUT OF SCOPE** — requires a Linux x86-64 host with a ROCm or CUDA toolkit and an
  R9700-class GPU; Docker on this Windows host provides no GPU access for those toolchains.
