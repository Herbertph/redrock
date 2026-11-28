# Mobile & UI test report — `full-test-cycle`

Author: `mobile-qa`. Date: 2026-11-28. Branch: `feature/full-test-cycle` (`HEAD` = `42e5f5c` plus this member's docs).
Test cases: `docs/test-cases/mobile-qa-ui-surface.md`. Raw results:
`docs/test-reports/raw/mobile-qa-full-test-cycle.json`.

## Verdict

**M-01: out of scope — the distribution ships no UI and no mobile client.** The plan's expectation is
confirmed by evidence in the build, the sources and the docs. The one exception is a pair of browser
assets that patch the *removed* upstream web app; they cannot run in this tree, which is recorded below
as a product/documentation inconsistency, not as a UI failure.

Nothing was started on this host (no server, no container), so there is no process to stop and
`docs/test-environment.md` needs no change from me.

## Results

| ID | Case | Result | Note |
| --- | --- | --- | --- |
| M-01 | UI/mobile surface inventory | **Passed** | 1376 tracked files, 2 UI-like files total, both in the inert `sycl/serve/web/` pair; no app/web packaging of any kind. |
| M-02 | Empty UI asset table, UI targets off | **Passed** | `std::array<llama_ui_asset, 0>`, `find_asset() -> nullptr`, `LLAMA_BUILD_UI`/`LLAMA_USE_PREBUILT_UI` forced OFF. |
| M-03 | Headless adapter serves JSON routes only | **Passed** | No HTML in `frontend/`, `src/`, `include/`; the UI route path resolves against the empty table. |
| M-04 | `sycl/serve/web/` browser assets — static review + runtime attempt | **Blocked** | Static review done; host script cannot start here: `ModuleNotFoundError: No module named 'serve'`. |

Counts: 4 planned, 4 done, 3 passed, 0 failed, 1 blocked.

## Evidence

### 1. No web or mobile packaging

```
$ git ls-files | wc -l                                        -> 1376
$ git ls-files | grep -Eic '\.(html|htm|css|js|jsx|ts|tsx|vue|svelte|dart|kt|swift|plist|ico)$'
                                                              -> 2
     sycl/serve/web/switcher.css
     sycl/serve/web/switcher.js
$ git ls-files | grep -Eic '(^|/)(android|ios|web|pwa|electron|tauri|capacitor)(/|$)'
                                                              -> 2  (the same two files)
$ git ls-files | grep -Eic 'manifest\.json|manifest\.webmanifest|service-worker|favicon|\.apk$|\.ipa$|\.appx$'
                                                              -> 0
$ grep -cE 'add_executable\([^)]*WIN32|MACOSX_BUNDLE|EMSCRIPTEN' CMakeLists.txt
                                                              -> 0
```

No PWA manifest, service worker, icon set, app bundle target, or JS toolchain at the repository root
(the only `package.json` files are inside the `third_party/llama.cpp` submodule, whose UI is not built —
see 2). `README.md:7` states the distribution "does not include an installer, a UI, a model download or
an active-installation switch", and `README.md:74` describes the adapter as using "an empty UI asset
table".

### 2. The embedded UI asset table is empty by construction

- `frontend/ui_stub/ui.h:19` — `const std::array<llama_ui_asset, 0> & llama_ui_get_assets();`
- `frontend/ui_stub/ui.cpp:6` — `llama_ui_find_asset()` returns `nullptr` for every name.
- `frontend/ui_stub/ui.cpp:9-13` — the single asset table is an empty static array.
- `CMakeLists.txt:2273-2274` — inside the `STRATA_FRONTEND` block, `LLAMA_BUILD_UI`,
  `LLAMA_USE_PREBUILT_UI`, `LLAMA_BUILD_APP` and `LLAMA_BUILD_SERVER` are forced `OFF`;
  `CMakeLists.txt:2267` says "Nothing here downloads: `LLAMA_USE_PREBUILT_UI` is off".
- `CMakeLists.txt:2283-2286` — the comment states the fork ships no UI and `frontend/ui_stub` supplies
  the empty table that `tools/server/server-http.cpp` needs.

Consequence, confirmed in the pinned submodule source: `server-http.cpp:190, 368, 391, 416` iterate /
look up `llama_ui_get_assets()` and `llama_ui_find_asset()`. With a 0-element table every UI request
misses — there is no index page, no CSS, no JS to serve, which is exactly what a headless deployment
wants.

### 3. Headless adapter: JSON only

- `frontend/main.cpp:183` — the HTTP thread answers `/health` (503 while the engine loads);
  `frontend/main.cpp:216` — the listener starts on `--host/--port` with `--api-key` support.
- `grep -rIl '<html\|<!DOCTYPE\|text/html' frontend src include` → 0 files. The fork's own sources
  contain no markup.
- `docs/BACKENDS.md` / `README.md:74` document the OpenAI-style `/v1/chat/completions`, `/v1/models`
  and `/health` routes; API QA (A-03) owns their verification.

### 4. The only browser assets: `sycl/serve/web/switcher.{js,css}` — static review, runtime blocked

What the widget does (`switcher.js`, 60 lines; `switcher.css`, 7 lines): `server_intel.py` injects a
"Model" menu into the header of upstream's web app when the run config names a `model_switcher` RPC.
A change stops the current server and loads another model on the same port, then reloads when `/health`
names the new model.

Static UI/accessibility observations (positive):

- The `<select>` has an accessible name (`aria-label="Model on the GPU"`, `switcher.js:9`), the header
  label is a real `<label>` (`switcher.js:5-6`), and the status line is a live region
  (`role="status"`, `switcher.js:10`).
- A visible focus indicator is defined (`switcher.css:6`: `:focus{outline:2px solid var(--st-focus);outline-offset:1px}`).
- A responsive rule narrows the control at phone width (`switcher.css:7`: `@media (max-width:640px)`
  hides the label/status text and caps the select at `max-width:150px`).
- The destructive switch asks for confirmation first (`switcher.js:34`), shows elapsed time and a
  6-minute failure message (`switcher.js:50-53`), and is hidden when fewer than two models are offered
  (`switcher.js:19`) — a sensible empty state.

Runtime attempts and result:

```
$ PYTHONDONTWRITEBYTECODE=1 python3 sycl/serve/server_intel.py --help
Traceback (most recent call last):
  File "...\sycl\serve\server_intel.py", line 32, in <module>
    import serve.server as S  # noqa: E402
ModuleNotFoundError: No module named 'serve'
```

`serve/` is deliberately absent: `UPSTREAM.md` "Removed → Rule 2, Python in the serving path" records
that the 92-file Python server, including its web UI, was replaced by the C++ front end. So the page
these files patch does not exist in this tree; the switcher can never be served here, and there is no
way to render it at 360 px or 1280 px on this host (also: no Intel GPU, no SYCL build, Linux-only
runtime). Static accessibility could not be verified visually either, because the widget's colours and
spacing come from custom properties (`--st-ink`, `--st-surface-2`, `--st-focus`, `--st-r-md`, …) that
the removed upstream stylesheet defined — **contrast is therefore unverifiable**, and the runtime part
of M-04 is Blocked with the message above as evidence.

## Defects and blockers

1. **GitHub issues are disabled on `Herbertph/redrock`** (`gh issue list` → "the 'Herbertph/redrock'
   repository has disabled issues"). I could not file the issue below, and neither can the other
   testers; QA Manager needs to decide how defects are recorded this cycle (enable issues, or deliver a
   defect list). This does not block M-01, which is a pass.

2. **Candidate product defect (low severity, documentation vs. code):** `docs/INTEL.md:9, 70, 407-418`
   documents `sycl/setup_intel.py` and `sycl/serve/server_intel.py` as the way to run PolyStrata on an
   Intel Arc, and `docs/INTEL.md:416` describes the Model menu `/health`-injected from
   `sycl/serve/web/switcher.js`. Both scripts import modules this tree removed
   (`import serve.server` → `ModuleNotFoundError: No module named 'serve'`;
   `python3 sycl/setup_intel.py --check` → `ModuleNotFoundError: No module named 'setup'`). Either the
   `sycl/` wrappers and their two web assets should be marked as upstream reference material, or
   `docs/INTEL.md` should say they target the upstream PolyStrata tree and cannot run here.
   Draft issue title/body (for QA Manager to file once the tracker accepts issues):
   *"sycl Intel wrappers and switcher web assets reference modules removed from this tree"* —
   steps: run the two commands above; expected: documented behaviour or an explicit "upstream only"
   note; actual: `ModuleNotFoundError` for `serve` and `setup`; impact: the Intel run instructions in
   `docs/INTEL.md` cannot be followed, and the only browser assets in the repository are unreachable.

## Not done / limits

- No phone or desktop rendering, touch, on-screen keyboard, zoom or contrast checks: no client exists
  to render, and none can be built on this Windows host (no C/C++ toolchain, no GPU).
- Engine-side UI flags inside the submodule (`third_party/llama.cpp/tools/ui`) were read only as
  context; the submodule's UI is excluded from the build and is not part of this distribution.
- M-04's runtime half stays Blocked until someone runs it on Linux with an Intel Arc and a served
  model; the static review above is complete.
