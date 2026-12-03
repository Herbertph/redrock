# Mobile & UI test cases — Redrock full test cycle

Author: `mobile-qa`. Cycle: `full-test-cycle`. Branch: `feature/full-test-cycle`.
Subject: Redrock @ `12489ff` with the cycle's QA docs on top.
Environment: Windows 11 / Git Bash / Python 3.12, offline, no GPU, no C/C++ toolchain
(see `docs/test-environment.md`). No service is started by this member — nothing to stop.

The plan (`docs/test-plan.md`, case `M-01`) asks one question: is there any mobile or UI surface to
test? These cases answer it in a way a reviewer can re-run, and record what the standard UI checklist
reduces to when the answer is "there is no screen".

## Checklist coverage (standard mobile/UI axes)

| Axis | Applies? | Why |
| --- | --- | --- |
| Layout / responsive breakpoints | No live surface | The shipped front end is headless (`frontend/ui_stub` asset table of 0 assets); no page is served by the distribution. |
| Touch targets / gestures | No | No touch-capable client ships, no app packaging (no APK/IPA/MSIX/PWA manifest). |
| Keyboard use / focus order | No live surface | Only browser asset in the tree patches a header tab that this distribution does not build or serve (see M-04). |
| Labels / accessible names | Static only | Reviewed statically in the one JS file present (M-04); not executable here. |
| Contrast | Not verifiable | The only CSS depends on custom properties defined by the removed upstream web UI. |
| Empty / error states | No live surface | Headless HTTP adapter has no HTML error page; `/health` etc. are JSON-only. |

## Cases

### M-01 — UI/mobile surface inventory

- Precondition: clean checkout of the cycle branch.
- Steps:
  1. `git ls-files | wc -l` and `git ls-files | grep -Ei "\.(html|htm|css|js|jsx|ts|tsx|vue|svelte|dart|kt|swift|plist|ico)$"`.
  2. `git ls-files | grep -iE "(^|/)(android|ios|web|pwa|electron|tauri|capacitor)(/|$)"`.
  3. `git ls-files | grep -iE "manifest\.json|manifest\.webmanifest|service-worker|favicon|\.apk$|\.ipa$|\.appx$"`.
  4. `grep -nE "add_executable|MACOSX_BUNDLE|WIN32|ANDROID|EMSCRIPTEN" CMakeLists.txt`.
- Expected: no web app, no mobile app target, no packaging wrapper; at most inert reference assets.
- Pass criteria: inventory recorded with evidence and a stated verdict.

### M-02 — Embedded UI asset table is empty and the UI targets are off

- Steps: read `frontend/ui_stub/ui.h`, `frontend/ui_stub/ui.cpp`, and the `STRATA_FRONTEND` block of
  `CMakeLists.txt`; confirm `LLAMA_BUILD_UI` / `LLAMA_USE_PREBUILT_UI` are forced off and the asset
  table type is `std::array<llama_ui_asset, 0>`.
- Expected: `llama_ui_find_asset()` always misses; nothing embeds HTML/CSS/JS in the binary.
- Pass criteria: both the type and the build flags match; no download of prebuilt UI.

### M-03 — Headless adapter serves JSON routes only

- Steps: read `frontend/main.cpp` route/listener wiring and the asset use in
  `third_party/llama.cpp/tools/server/server-http.cpp`; `grep -rIn "<html\|<!DOCTYPE\|text/html"
  frontend src include`.
- Expected: `/health`, `/v1/models`, `/v1/chat/completions` (and the documented protocol) answer JSON;
  no HTML page or static file route has assets to serve.
- Pass criteria: no HTML in the fork's own sources; UI request path resolves to the empty table.

### M-04 — The only browser assets (`sycl/serve/web/`): static UI/a11y review, runtime attempt

- Steps:
  1. Read `sycl/serve/web/switcher.js` and `switcher.css`; check labels, roles, focus visibility,
     responsive rule, destructive-action confirmation, empty/error handling.
  2. Attempt to run the page that injects them on this host:
     `PYTHONDONTWRITEBYTECODE=1 python3 sycl/serve/server_intel.py --help`.
- Expected: a static review of the widget; if the host script runs, check the page at 360 px and
  1280 px widths in a browser.
- Pass criteria for runtime: script starts and the page renders. If it cannot start, record Blocked with
  the exact message (no silent skip).

## Out of scope (recorded, not tested)

- Phone/desktop rendering, touch, on-screen keyboard, safe areas, orientation, zoom: no runnable client
  exists in this distribution, and none can be built on this host (no toolchain) or run without an
  Intel GPU + Linux (`sycl/serve` path).
- Engine/GPU qualification, protocol execution, packaging: owned by `functional-qa`, `api-qa`,
  `automation-qa` per the plan.
