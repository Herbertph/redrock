# API / protocol test report — full test cycle

Member: `api-qa`. Cycle: `full-test-cycle`. Branch: `feature/full-test-cycle`.
Date: 2026-11-28. Subject: Redrock `42e5f5c` on branch `feature/full-test-cycle`.
Cases: `docs/test-cases/api-qa-full-test-cycle.md`. Raw results:
`docs/test-reports/raw/api-qa-full-test-cycle.json`.

## Environment

Reused the setup recorded in `docs/test-environment.md`; nothing had to be restarted and nothing was
started that needs stopping (no services, no ports). All checks are static source/document inspection
plus one refused build invocation — no engine or adapter process exists on this host.

## Result

| Case | What it checks | Verdict |
| --- | --- | --- |
| A-01 | `docs/BACKENDS.md` vs `PLAN.md` §1 protocol verb sets | **Failed** — DEF-01 |
| A-02 | Documented verbs present in adapter/engine source | Passed |
| A-03 | `/v1/chat/completions`, `/v1/models`, `/health` registered in adapter | Passed |
| A-04 | Runtime protocol execution on this host | Blocked (platform) |

4 planned, 4 executed: 2 passed, 1 failed, 1 blocked.

## Defects

### DEF-01 (A-01, Failed) — `docs/BACKENDS.md` does not document the protocol that the adapter and README cite it for

Evidence

- The page's only protocol content is §"How a backend works", lines 123–137, and it names just
  `GEN` (127–128), `GENI` (135), `T` (128) and `DONE` (128).
- Full-file literal grep of the 2,009-line page: `BGEN` 0, `STOP` 0, `QUIT` 0, `SAVE` 0,
  `RESTORE` 0, `PP` 0, `ERR` 0, `FATAL` 0, `INFO` 0, `READY` 0, `RESUME` 0, `REUSED` 0 hits.
  `VRAM` appears only as prose about video memory, never as a command. 9 of the 12 tokens that
  `docs/test-plan.md` (A-01) and `docs/test-requirements.md` (R4.1) expect are missing.
- `PLAN.md` §1 (lines 21–31) carries the complete set and is the only place the handshake is
  specified.
- Documents and code that point at this page for content it does not have:
  `README.md:72` ("the retained [protocol documentation](docs/BACKENDS.md) … describe[s] `READY`,
  `GEN`, `T`, `DONE`, errors and cancellation"), `frontend/engine.hpp:4` (`PP`, `RESUME`, `DONE`,
  `ERR`, `STOP`, `QUIT` attributed to `docs/BACKENDS.md` "How a backend works"),
  `frontend/tests/fake-engine.py:2`, `CLAUDE.md:15`, `UPSTREAM.md:64,137`.
- Impact: `README.md:74` invites "direct token-protocol integration", i.e. third-party backend
  programs. With this page alone an integrator cannot implement the `READY` handshake, `STOP`
  cancellation (both required by `frontend/engine.hpp:135,177`) or the `QUIT`/`ERR`/`FATAL` paths.
  No runtime impact on the shipped pair; documentation and integration impact only.

Severity: documentation, medium (misleading for integrators, contradicts README).

### DEF-02 (A-03 observation) — `docs/BACKENDS.md` documents an install, CLI and model-management surface that does not exist in this distribution

Evidence

- Install: `./setup.sh --family qwen36|ornith|gemma4|tiel|minicpmv` (lines 35–53, 83, 107),
  `START-HERE.bat` / `python setup.py` (line 90); `./setup.sh --check` (line 103).
- CLI: `python polystrata.py --list-models` / `--model …` (lines 246–252), `python polystrata.py
  benchmark` (line 299), the chat `/model …` commands (lines 257–265).
- Model management: `serve/models.py` (line 216), `GET /api/models`, `GET /api/models/current`,
  `POST /api/models/load`, `POST /api/models/unload` (lines 271–276), a web page model list
  (lines 267, 102).
- Missing in the checkout: no `setup.py`, `setup.sh`, `START-HERE.bat`, `polystrata.py`, `serve/`
  directory; `grep '"/api/' frontend/` finds no route.
- `PLAN.md` §3 lines 88 and 91 record that the web UI, model switching, load/unload and the MCP hub
  are dropped in v1 — so the page describes retired upstream surface without saying so.
- Impact: a user following the shipped documentation runs commands that fail immediately. The page
  carries no "inherited upstream user guide, not Redrock installation" notice.

Severity: documentation, medium (user-facing dead instructions).

## Ready-to-file issue drafts (not filed — see blocker)

**Filing is blocked: `Herbertph/redrock` has GitHub issues disabled**
(`gh api repos/Herbertph/redrock --jq .has_issues` → `false`; `gh issue list` →
`the 'Herbertph/redrock' repository has disabled issues`). Both drafts below are final and can be
filed unchanged once issues are enabled, or moved to whatever tracker Herbert prefers.

**DEF-01**

> Title: `docs/BACKENDS.md` does not document the engine protocol it is cited for
>
> `README.md:72` calls `docs/BACKENDS.md` "the retained protocol documentation" and says it describes
> `READY`, `GEN`, `T`, `DONE`, errors and cancellation. `frontend/engine.hpp:4` cites its "How a
> backend works" section for `PP`, `RESUME`, `DONE`, `ERR`, `STOP` and `QUIT`. `CLAUDE.md:15`,
> `UPSTREAM.md:64,137` and `frontend/tests/fake-engine.py:2` repeat the reference.
>
> The page (2,009 lines) names only `GEN`, `GENI`, `T` and `DONE`, all inside prose at lines 123–137.
> It contains no occurrence of `BGEN`, `STOP`, `QUIT`, `SAVE`, `RESTORE`, `PP`, `ERR`, `FATAL`,
> `INFO`, `READY`, `RESUME` or `REUSED`, and `VRAM` appears only as prose about video memory.
> `PLAN.md` §1 (lines 21–31) holds the only complete statement of the protocol.
>
> Reproduction: `grep -c QUIT docs/BACKENDS.md` → 0 (likewise for each token above); compare with
> `PLAN.md:24-31`.
>
> Why it matters: `README.md:74` invites direct token-protocol integration. From this page an
> integrator cannot implement the `READY` handshake or `STOP` cancellation that
> `frontend/engine.hpp:135,177` requires, nor the `QUIT`/`ERR`/`FATAL` paths used at
> `frontend/engine.hpp:148-155, 225, 367-372`.
>
> Expected: one reference section listing every command (`GEN`, `GENI`, `BGEN`, `BSTOP`, `BYIELD`,
> `STOP`, `QUIT`, `SAVE`, `RESTORE`, `VRAM`) and every response (`INFO`, `READY`, `T`, `PP`,
> `RESUME`, `REUSED`, `DONE`, `ERR`, `FATAL`) with their fields and which engine implements each —
> including that `strata-poly` implements no `SAVE`/`RESTORE`.

**DEF-02**

> Title: `docs/BACKENDS.md` documents `setup.sh`, `polystrata.py` and `/api/models` routes that this distribution does not contain
>
> The page tells the reader to run `./setup.sh --family qwen36` (lines 35–53, 83, 107),
> `START-HERE.bat` (line 90), `python polystrata.py --list-models` (lines 246–252) and
> `python polystrata.py benchmark` (line 299), to read `serve/models.py` (line 216), and to call
> `GET /api/models`, `GET /api/models/current`, `POST /api/models/load`,
> `POST /api/models/unload` (lines 271–276).
>
> None of these exist at `42e5f5c`: no `setup.py`, `setup.sh`, `START-HERE.bat`, `polystrata.py` or
> `serve/` in the tree, and `frontend/strata_context.cpp:1719-1732` registers no `/api/` route.
> `PLAN.md` §3 (lines 88, 91) records the web UI and model switching/load/unload as dropped in v1.
>
> Reproduction: `ls setup.sh setup.py polystrata.py START-HERE.bat serve` → all absent;
> `grep -rn '"/api/' frontend/` → no match.
>
> Expected: either drop these sections from the shipped page or mark the page as inherited upstream
> PolyStrata user documentation that does not describe Redrock installation or serving, so a reader
> is not sent to commands that fail.

## Blocked, with what was tried

- **A-04 runtime protocol coverage** — tried the toolchain probe (`cmake`, `make`, `g++`, `clang++`,
  `nvcc`, `hipcc`, `cc`: all absent), an artifact probe (no `build/`, no engine binary), the
  supported entry point (`tools/redrock.py build …` → "This bootstrap supports Linux x86-64 build
  recipes only.", exit 1, no candidate directory), and a model-input probe (no qualified model
  file). The cycle's own rule (`docs/test-environment.md:54`) forbids installing toolchains here.
  Needs: a Linux x86-64 host with CMake 3.24+, CUDA or ROCm, and the pinned model inputs. Nothing
  Herbert must buy.
- **Filing DEF-01/DEF-02** — GitHub issues are disabled on `Herbertph/redrock`. Needs: Herbert
  enables issues on the repository (or names the tracker to use); the two drafts above are ready.

## Observations handed forward (not defects)

- `frontend/tests/fake-engine.py` cannot complete a request on Windows: `stop_requested()` calls
  `select.select([sys.stdin], …)` (`fake-engine.py:52`), which raises on a Windows text stdin, so the
  probe printed `INFO`/`READY`/`RESUME`/`PP` and then aborted before `T`/`DONE`. It is a Linux-only
  fixture for a C++ suite that needs a compiler anyway, so no case here failed on it; noted for
  `automation-qa` in case they run fixtures on this host.
- `PLAN.md` §3 line 92 says `SAVE`/`RESTORE` are "drop[ped] in v1; engine keeps the feature". True of
  `strata` (`src/program/generate.cpp:11387-11397`) but not of `strata-poly`
  (`src/poly/main.cpp` has no `SAVE`/`RESTORE`). Recorded with DEF-01's expected rewrite rather than
  as a separate defect.
