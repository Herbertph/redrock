# API / protocol test cases — full test cycle

Owner: `api-qa`. Cycle: `full-test-cycle`. Branch: `feature/full-test-cycle`. Date: 2026-11-28.

Subject: Redrock at `42e5f5c` — the retained headless adapter (`frontend/`), the engine protocol
documentation (`docs/BACKENDS.md`, `PLAN.md` §1) and the engine sources (`src/poly/main.cpp`,
`src/program/generate.cpp`). Case IDs are the ones assigned to `api-qa` in `docs/test-plan.md`.

Host: Windows 11 / Git Bash / Python 3.12.10, no C/C++ toolchain, no GPU toolkit, no engine binary
(see `docs/test-environment.md`). Cases that need a running engine are therefore attempt-then-Block,
never skipped silently.

---

## A-01 — Protocol verbs in `docs/BACKENDS.md` vs the protocol block in `PLAN.md` §1

**Requirement:** R4.1 — the protocol documented in `docs/BACKENDS.md` (commands `GEN`, `BGEN`,
`STOP`, `QUIT`, `SAVE`, `RESTORE`, `VRAM`; responses `INFO`, `READY`, `T`, `PP`, `DONE`, `ERR`,
`FATAL`) is consistent with `PLAN.md`.

**Expected:** both documents name the same command and response verb sets; the expected set for this
case is `GEN`, `BGEN`, `STOP`, `QUIT`, `SAVE`, `RESTORE`, `VRAM` and `T`, `PP`, `DONE`, `ERR`,
`FATAL` (12 tokens).

**Steps**

1. Read `PLAN.md` §1, lines 21–31 (the protocol block).
2. Read `docs/BACKENDS.md` in full; the only protocol content is §"How a backend works"
   (lines 123–137).
3. Count each of the 12 expected tokens across the whole of `docs/BACKENDS.md` (literal grep, full
   file, no path filter).

**Actual**

- `PLAN.md` §1 carries all 12 expected tokens, plus `GENI`, `BSTOP`, `BYIELD`, `INFO`, `READY`,
  `RESUME`, `REUSED` (line 24–31).
- `docs/BACKENDS.md` carries **3 of 12**: `GEN` (lines 127–128), `T` (line 128), `DONE` (line 128);
  it also mentions `GENI` (line 135). It contains **no** occurrence of `BGEN`, `STOP`, `QUIT`,
  `SAVE`, `RESTORE`, `PP`, `ERR`, `FATAL` anywhere in its 2,009 lines. `VRAM` occurs 30+ times but
  only as prose about video memory, never as a protocol command.
- The handshake and cancellation tokens the adapter depends on are therefore undocumented:
  `READY` is required before any request (`frontend/engine.hpp:135`), `STOP` cancels
  (`frontend/engine.hpp:177`), `QUIT` ends the child (`frontend/engine.hpp:225`).
- Contradiction with claims that point at this page: `README.md:72` states the retained protocol
  documentation "describe[s] `READY`, `GEN`, `T`, `DONE`, errors and cancellation" and
  `frontend/engine.hpp:4` cites `docs/BACKENDS.md` §"How a backend works" for `PP`, `RESUME`,
  `DONE`, `ERR`, `STOP` and `QUIT`.

**Verdict: Failed** — documentation gap, defect DEF-01.

---

## A-02 — Documented verbs present in the adapter / engine source

**Requirement:** R4.1 — the documented protocol is present in the retained adapter or engine source.

**Expected:** every command and response token documented in `docs/BACKENDS.md` appears in
`frontend/engine.hpp` or the engine source (`GEN`, `GENI`, `T`, `DONE` — the four tokens the page
actually names).

**Steps**

1. Take the documented tokens from A-01 (`GEN`, `GENI`, `T`, `DONE`).
2. Grep `frontend/engine.hpp` for each.
3. Grep the engine sources `src/poly/main.cpp` (`strata-poly`) and `src/program/generate.cpp`
   (`strata`) for the same tokens, both on the send path and on the emit path.
4. Cross-check the wider `PLAN.md` verb set against the adapter, so an absence is not mistaken for
   a defect where `PLAN.md` §3 drops a feature on purpose.

**Actual**

| Token | Adapter `frontend/engine.hpp` | Engine source |
| --- | --- | --- |
| `GEN` | line 3 (protocol comment), 160–173 (`send_request` builds `GEN <max_new> key=value… <ids>`) | `src/poly/main.cpp:794` (dispatch guard), `src/program/generate.cpp:11621` range |
| `GENI` | line 160 (`header` is `GEN` or `GENI … <file>`) | `src/poly/main.cpp:544, 746`; `src/program/generate.cpp:10557` |
| `T` | line 348 (`classify`: `T <id>` → `TOKEN`) | `src/poly/main.cpp:846`; `src/program/generate.cpp:14054, 14394` |
| `DONE` | line 351 (`classify`: `DONE <generated> <prompt> …`) | `src/poly/main.cpp:881`; `src/program/generate.cpp:14620` |

Wider cross-check (not part of the A-02 expectation, recorded so the absence is explained):
`STOP` (`engine.hpp:177`), `QUIT` (`:225`), `PP` (`:358`), `RESUME` (`:361`), `REUSED` (`:364`),
`ERR` (`:367`), `FATAL` (`:370`), `INFO`/`READY` (`:135, :144`), `VRAM` (`:202`) are all handled.
`BGEN`/`BSTOP`/`BYIELD` and `SAVE`/`RESTORE` are absent from the adapter, which is what `PLAN.md`
§3 lines 90 and 92 prescribe ("drop in v1"); the engines still implement them
(`src/poly/main.cpp:687–746` for `BSTOP`/`BYIELD`/`BGEN`, `src/program/generate.cpp:11333, 11397`
for `BGEN` and `SAVE`/`RESTORE`). `strata-poly` implements `VRAM` (`src/poly/main.cpp:756`).

**Verdict: Passed** — 4 of 4 documented tokens present in adapter and engine source.

---

## A-03 — Headless adapter registers the documented OpenAI-style routes

**Requirement:** R4.2 — the headless adapter exposes `/v1/chat/completions`, `/v1/models` and
`/health` as documented.

**Expected:** the three routes are registered in the retained adapter source.

**Steps**

1. Grep `frontend/` for `http.get`/`http.post` route registrations (`strata_context.cpp`).
2. Confirm each of the three documented paths.
3. Record the surrounding route table to see which other surface the adapter claims.

**Actual** — `frontend/strata_context.cpp`, `init_routes()`, lines 1719–1732:

```
http.get ("/health",              ex_wrapper(get_health));      // :1722
http.get ("/v1/health",           ex_wrapper(get_health));      // :1723
http.get ("/props",               ex_wrapper(get_props));       // :1724
http.get ("/models",              ex_wrapper(get_models));      // :1725
http.get ("/v1/models",           ex_wrapper(get_models));      // :1726
http.post("/completion",          ex_wrapper(post_completions));// :1727
http.post("/completions",         ex_wrapper(post_completions));
http.post("/v1/completions",      ex_wrapper(post_completions_oai));
http.post("/chat/completions",    ex_wrapper(post_chat_completions));
http.post("/v1/chat/completions", ex_wrapper(post_chat_completions)); // :1731
http.post("/tokenize",            ex_wrapper(post_tokenize));
http.post("/detokenize",          ex_wrapper(post_detokenize));
http.post("/apply-template",      ex_wrapper(post_apply_template));
```

`/health` answers 503 while the engine loads and 200 after ready (`frontend/main.cpp:183`,
`frontend/main.cpp:215`). README.md:74 and PLAN.md §3 both name the same three routes.

**Observation (not part of this case's verdict, defect DEF-02):** `docs/BACKENDS.md:271-276`
documents `GET /api/models`, `GET /api/models/current`, `POST /api/models/load` and
`POST /api/models/unload`. No `/api/` route exists in the adapter
(`grep '"/api/' frontend/` → no match), which matches `PLAN.md` §3 line 91 ("Model switching,
load/unload … drop in v1"). The same page's install and CLI sections name `./setup.sh`,
`START-HERE.bat`, `python polystrata.py …` and `serve/models.py`, none of which exist in this
distribution.

**Verdict: Passed** — all three documented routes are registered in the retained adapter.

---

## A-04 — Attempt runtime protocol execution on this host

**Requirement:** R4.3 — runtime protocol behavior is executable only on a provisioned Linux+GPU
machine; on other hosts it is documented as blocked, never faked.

**Expected:** an attempt is made to run the engine protocol for real; if that cannot work here, the
attempt and its refusal are recorded.

**Steps and observed output**

1. Toolchain probe — `command -v` for each prerequisite named in `README.md:29`:
   `cmake` ABSENT, `make` ABSENT, `g++` ABSENT, `clang++` ABSENT, `nvcc` ABSENT, `hipcc` ABSENT,
   `cc` ABSENT; `cmake --version` → `bash: cmake: command not found`.
2. Artifact probe — no `build/` directory; no `strata`, `strata-poly` or `unbiased-strata` executable
   anywhere outside `third_party/`.
3. Attempt to obtain an engine binary through the supported entry point:
   `python3 tools/redrock.py build --engine strata-poly --backend hip --arch gfx1201 --candidate
   C:\Users\herbe\AppData\Local\Temp\opencode\a04\cand` →
   `redrock: This bootstrap supports Linux x86-64 build recipes only.` exit 1; the candidate
   directory was not created.
4. Model-input probe — no qualified model file in the tree: the only GGUF files are the vocab-only
   fixtures under `third_party/llama.cpp/models/` and the experimental speed-projection record
   `data/experimental-speed-projection/*.gguf`.
5. Supplementary fixture probe (explicitly **not** product evidence): the repo's own stand-in
   `frontend/tests/fake-engine.py` was driven over stdin. It answered
   `INFO engine=fake batch_slots=0` / `READY 4096 stop`, and on `GEN 2 5,6` emitted `RESUME 0` and
   `PP 2 2 1 1000`, then aborted on `select.select([sys.stdin], …)` before any `T`/`DONE`: the
   fixture reads a real file descriptor and does not run on Windows. `QUIT` alone exits 0.
6. Environment rule `docs/test-environment.md:54` forbids installing toolchains or packages this
   cycle, so steps 1–3 cannot be remedied on this host.

**Actual:** no engine process exists to talk to, so no `GEN`/`GENI` request, `T`/`PP`/`DONE`
response, `STOP` cancellation, `VRAM` reply or `QUIT` shutdown can be exercised against the
product. The line protocol is covered on this host only by static evidence (A-01/A-02/A-03) and by
the adapter's own unit suite, which needs the same missing compiler.

**Verdict: Blocked (platform)** — needs a Linux x86-64 host with CMake 3.24+, the vendor toolkit
(CUDA or HIP/ROCm) and a qualified model file. Nothing was faked; no substitution test counts as
runtime coverage.
