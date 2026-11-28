# Functional test cases — new full test cycle (`new-full-test-cycle`)

Author: functional-qa, 2026-11-28. Subject: Redrock `main` @ `12489ff` (wrapper
`tools/redrock.py`, blob `362ddcd2e9ec4954a3b2ffad1399a7b18e9d1a52`, unchanged from `main` through
the branch tips tested). Plan: `docs/test-plan.md` F-01…F-06. Requirements: `docs/test-requirements.md`
RQ-1…RQ-6. Environment: `docs/test-environment.md`.

All cases are offline/local and exercise the documented entry point exactly as a user would
(`python3 tools/redrock.py …`). No product code, test code or fixture inside the checkout is
modified; state is mutated only in a disposable temp clone and in `/tmp` inside the container.

## Common setup (every case)

- Host: Windows 11, Git Bash. No toolchains, no GPU — host is used only for the platform-gate case.
- Primary execution: Linux container, image `python:3.11-slim` (Docker Desktop 29.0.1), a temp plain
  clone mounted at `/workspace`. The clone is created with `core.autocrlf=false` so Git sees a clean
  worktree on Linux (see `docs/test-environment.md`, functional-qa note).
- Container packages installed for the run: `git`; `cmake` only from case F-03.3 onward. No C/C++,
  HIP or CUDA toolchain is installed anywhere.
- `PYTHONDONTWRITEBYTECODE=1` on all runs. All candidate paths are under `/tmp` (outside the checkout).

## F-01 — `prepare` initializes the pinned dependency and refuses every non-clean state

Precondition: clone with an uninitialized submodule directory (empty/absent `third_party/llama.cpp`).

| Step | Action | Expected |
| --- | --- | --- |
| F-01.1 | `python3 tools/redrock.py prepare` on a clean, unprepared clone (network on) | exit 0; `third_party/llama.cpp` HEAD == `git ls-tree HEAD third_party/llama.cpp` == `redrock.lock.json` `llama_cpp.commit` == `db1f382bb25f9cc481893105dbead09c86a52f01`; prints "Pinned dependency is ready." |
| F-01.2 | put a file in an empty `third_party/llama.cpp` and run `prepare` | exit 1, "Dependency directory is nonempty; preserve it…"; the local file is kept |
| F-01.3 | check the submodule out at another commit (`HEAD~1`), run `prepare` and `check` | both exit 1, "Dependency revision mismatch; preserve local work and check out the locked commit explicitly." |
| F-01.4 | append a line to a tracked submodule file, run `prepare` and `check` | both exit 1, "Source is not clean: …/third_party/llama.cpp…" |
| F-01.5 | append a line to a tracked root file (`README.md`), run `check` | exit 1, "Source is not clean: /workspace…" |
| F-01.6 | `prepare --remote` | exit 2, argparse "unrecognized arguments: --remote"; `prepare -h` lists no `--remote`; nothing is initialized |
| F-01.7 | commit a `redrock.lock.json` whose `llama_cpp.commit` differs from HEAD's gitlink; run `check`, `prepare`, `build` | all exit 1, "Dependency lock differs from HEAD's gitlink; review and commit the pins together."; no candidate created |
| F-01.8 | `prepare` again on the already prepared, clean tree | exit 0, "Pinned dependency is ready."; submodule HEAD unchanged, worktree clean (no update, no fetch, no `--remote` fallback) |

## F-02 — `check` gate: explicit failure before prepare, offline pass after, idempotent

Precondition: clean clone, submodule not yet initialized.

| Step | Action | Expected |
| --- | --- | --- |
| F-02.1 | `check` before `prepare` | exit 1, "Dependency is missing; run python3 tools/redrock.py prepare explicitly (network required)." — an actionable instruction, no traceback |
| F-02.2 | `prepare`, then `check` | exit 0 and a JSON document on stdout |
| F-02.3 | run `check` twice, compare stdout byte for byte | identical output (`cmp`), both exit 0 |
| F-02.4 | run `check` and `prepare` in a container started with `--network none` | both exit 0 (no DNS, no routes) — the gates are truly offline; a dirty tree still fails there with exit 1 |
| F-02.5 | inspect the JSON | keys `redrock_commit` and `sources` (`unbiased_strata`, `llama_cpp`, `rdna4_comparison`, `rocr_r9700`, `inkling_hip_slice`) with the pinned commits |

## F-03 — `build` gates: platform gate on the host, missing-tool failure and `INCOMPLETE` semantics in Linux

| Step | Action | Expected |
| --- | --- | --- |
| F-03.1 | **Host (Windows)**: `build --backend hip --arch gfx1201 --engine strata --candidate <temp path outside checkout>` | exit 1, "This bootstrap supports Linux x86-64 build recipes only."; candidate path not created; worktree unchanged |
| F-03.2 | **Host**: same command with an unsupported arch, an in-checkout candidate path, and an ambient `CMAKE_BUILD_TYPE` | the platform-gate message each time — the gate fires before any other validation or candidate work |
| F-03.3 | **Container, no cmake**: valid HIP build | exit 1, "Required tool 'cmake' is missing. Provision it explicitly; Redrock installs nothing."; no candidate |
| F-03.4 | **Container, cmake only**: HIP build, CUDA build, and HIP with an explicit absent `--gpu-compiler`; then with resolvable `--cc/--cxx` shims so the GPU tool is reached | exit 1 each; "Required tool 'c++' is missing…", "Required tool 'clang++' is missing…", "Required tool 'nvcc' is missing…", "Required tool '/opt/rocm/llvm/bin/clang++' is missing…"; no candidate directory in any case |
| F-03.5 | **Container**: HIP build with resolvable but failing compiler shims (configure fails) | exit 1; stderr "Candidate is incomplete and retained at <path>; choose a new path for a retry."; candidate root contains `INCOMPLETE` and `build/`, no `runtime/`, no `build.json`; marker text unchanged |
| F-03.6 | repeat the same failing build on the same candidate path | exit 1, "Candidate already exists; choose a new path. Existing installations are never replaced." |
| F-03.7 | after all refused/failed builds, inspect the checkout and the dependency | worktree clean, submodule HEAD still the pinned commit, no `_deps`/fetch content under the candidate, configure flags keep `FETCHCONTENT_FULLY_DISCONNECTED=ON` |

## F-04 — Build argument validation happens before any candidate creation

Precondition: clean prepared clone; `cmake` installed so the only variable is the argument
(or no tool needed at all for the argument checks, which run first).

| Step | Action | Expected |
| --- | --- | --- |
| F-04.1 | `--backend hip --arch gfx900` | exit 1, "Architecture 'gfx900' is not a Redrock hip target; choose ('gfx1201', 'gfx1101')." |
| F-04.2 | `--backend cuda --arch 80` | exit 1, "Architecture '80' is not a Redrock cuda target; choose ('86',)." |
| F-04.3 | `--engine strata-ik2 --backend cuda --arch 86` | exit 1, "strata-ik2 candidates currently require HIP and gfx1201 (one R9700)." |
| F-04.4 | `--engine strata-ik2 --backend hip --arch gfx1101` | same refusal (ik2 is gfx1201 only) |
| F-04.5 | `--engine nope`; omit `--backend`; omit `--arch`; omit `--candidate` | exit 2, argparse usage/error naming the bad or missing argument |
| F-04.6 | `--jobs 0` and `--jobs -3` | exit 1, "--jobs must be positive." |
| F-04.7 | `--candidate /workspace/cand` (inside checkout) and `--candidate /` (contains checkout) | exit 1, "Candidate must be outside the source checkout and must not contain it."; nothing created |
| F-04.8 | `--candidate <existing empty directory>` | exit 1, "Candidate already exists; choose a new path…"; the existing directory's content is untouched |
| F-04.9 | ambient `CMAKE_BUILD_TYPE=Debug`; `CXXFLAGS=-O0`; `CC=gcc CXX=g++ NVCC_ARCH=sm_86` | exit 1, "Unset ambient build overrides: <names sorted>. Select compilers with --cc, --cxx and --gpu-compiler."; no candidate directory created in any of the three runs |

## F-05 — Strict-source gates apply to `check` and `build`

| Step | Action | Expected |
| --- | --- | --- |
| F-05.1 | create an untracked file `stray-untracked.txt` in the checkout root; run `check`, then `build` with a fresh valid candidate path | both exit 1, "Source is not clean: /workspace. Commit changes and move generated files outside the checkout."; no candidate created |
| F-05.2 | modify a tracked source (`README.md`); run `build` with a fresh valid candidate path | exit 1, same message; no candidate created |
| F-05.3 | create a file matching `.gitignore` (`ignored-scratch.log`); run `check` | exit 1, same message (ignored files count as dirty, as documented) |
| F-05.4 | remove the dirt; re-run `check` | exit 0, worktree clean — no residue from the refusals |

## F-06 — Runtime candidate qualification — OUT OF SCOPE

Requires a Linux x86-64 host with a ROCm (HIP) or CUDA toolkit and the selected AMD R9700
(`gfx1201`) GPU, plus model/pack inputs. Docker on this Windows host provides no GPU passthrough for
those toolkits, so no candidate can be compiled or run here. Recorded as `outOfScope`; the single
hardware requirement is: a Linux x86-64 machine with an R9700-class GPU and the matching ROCm/CUDA
toolkit.
