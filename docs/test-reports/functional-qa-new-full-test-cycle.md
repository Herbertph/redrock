# Functional test report — new full test cycle (`new-full-test-cycle`)

Author: functional-qa, 2026-11-28. Subject: Redrock `main` @ `12489ff`, branch
`feature/new-full-test-cycle` (tested with the branch tip at clone time `9745767`; `tools/redrock.py`
is blob `362ddcd2…` and identical to `main`). Cases and expectations:
`docs/test-cases/functional-qa-new-full-test-cycle.md`; plan: `docs/test-plan.md` F-01…F-06.
Environment: `docs/test-environment.md` recipe (Docker Desktop 29.0.1, image `python:3.11-slim`,
temp clone `C:/Users/herbe/AppData/Local/Temp/opencode/fqa-clone` mounted at `/workspace`).

## Summary

| Case | What | Result |
| --- | --- | --- |
| F-01 | `prepare` pinned-submodule contract and all refusal states (8 sub-checks) | **PASS** |
| F-02 | `check` gate: explicit failure before prepare, offline pass after, idempotent (5) | **PASS** |
| F-03 | `build` gates: host platform gate, missing-tool failures, `INCOMPLETE`, no acquisition (7) | **PASS** |
| F-04 | Build argument validation before candidate creation (9) | **PASS** |
| F-05 | Strict-source gates on `check` and `build` (4) | **PASS** |
| F-06 | Runtime candidate qualification | **OUT OF SCOPE** (Linux + ROCm/CUDA + R9700 GPU) |

**New defects filed: none.** Every documented refusal fired with its documented message and exit
code, in the documented order, and no refusal created build state, acquired dependencies or changed
the source identity. The two prior-cycle documentation defects (#3, #4) and the rename-test defect
(#5) are outside this case set and are covered by api-qa and regression-qa.

Machine results: `docs/test-reports/raw/functional-qa-new-full-test-cycle.json`. Raw run logs
(`fqa-phaseA.log`, `fqa-phaseB.log`, `fqa-phaseC.log`) stay outside the repository under
`C:/Users/herbe/AppData/Local/Temp/opencode/`.

## F-01 — `prepare` — PASS (8/8)

- **F-01.1** Clean clone, uninitialized submodule, network on: exit 0. Submodule HEAD, HEAD's gitlink
  and `redrock.lock.json` all equal `db1f382bb25f9cc481893105dbead09c86a52f01`;
  `git submodule status` reports the pinned commit (`v0.4.1-108-gdb1f382bb`), never a branch head.
- **F-01.2** Non-empty dependency directory: exit 1, "Dependency directory is nonempty; preserve it
  before initializing the pinned submodule."; the local file survived untouched.
- **F-01.3** Submodule checked out at `HEAD~1` (`213a377…`): `prepare` and `check` both exit 1,
  "Dependency revision mismatch; preserve local work and check out the locked commit explicitly."
- **F-01.4** One appended line in `third_party/llama.cpp/README.md`: `prepare` and `check` exit 1,
  "Source is not clean: /workspace/third_party/llama.cpp…".
- **F-01.5** One appended line in the root `README.md`: `check` exits 1, "Source is not clean:
  /workspace…".
- **F-01.6** `prepare --remote`: exit 2, "unrecognized arguments: --remote"; `prepare -h` offers only
  `-h`; no initialization happened. A remote-tracking path is not reachable through the entry point.
- **F-01.7** Locally committed lock file whose `llama_cpp.commit` disagrees with HEAD's gitlink
  (simulating a drifted pin): `check`, `prepare` and `build` all exit 1, "Dependency lock differs
  from HEAD's gitlink; review and commit the pins together."; no candidate created. The pin
  cross-check is real, not documentation only.
- **F-01.8** `prepare` on the already prepared clean tree: exit 0, no change to the submodule HEAD,
  worktree still clean — it does not update or fetch an existing checkout.

## F-02 — `check` gate — PASS (5/5)

- **F-02.1** Before `prepare`: exit 1, "Dependency is missing; run python3 tools/redrock.py prepare
  explicitly (network required)." — an instruction, no traceback, no exit-0 false pass.
- **F-02.2/F-02.5** After `prepare`: exit 0 and a JSON document with `redrock_commit` and `sources`
  (`unbiased_strata` `9f751922…`, `llama_cpp` `db1f382…`, `rdna4_comparison` `e128da05…`,
  `rocr_r9700` `f999715d…`, `inkling_hip_slice` `53885cef…`).
- **F-02.3** Two consecutive runs: byte-identical stdout (`cmp` clean), both exit 0 — idempotent.
- **F-02.4** In a container started with `--network none` (no DNS, no routes — verified), `check` and
  `prepare` both still exit 0, and a dirty tree still fails with exit 1. The offline claim in
  README §Prepare is true.

## F-03 — `build` gates — PASS (7/7)

- **F-03.1/F-03.2** Host (Windows): exit 1, "This bootstrap supports Linux x86-64 build recipes
  only." The gate precedes argument validation, candidate-path validation and ambient-env checks
  (all three variants return the platform message), and no candidate path is created.
- **F-03.3** Linux, no `cmake`: exit 1, "Required tool 'cmake' is missing. Provision it explicitly;
  Redrock installs nothing."; no candidate.
- **F-03.4** Linux, `cmake` 3.31.6 present, no C/C++ or GPU toolchain: "Required tool 'c++' is
  missing…"; with `--cc/--cxx` resolvable shims: "Required tool 'clang++' is missing…" (HIP),
  "Required tool 'nvcc' is missing…" (CUDA), and "Required tool '/opt/rocm/llvm/bin/clang++' is
  missing…" for an absent explicit `--gpu-compiler`. No candidate directory in any of the four runs;
  nothing was installed or downloaded by the wrapper.
- **F-03.5** Resolvable but failing compiler shims: configure fails, exit 1, stderr "Candidate is
  incomplete and retained at /tmp/cand-b5; choose a new path for a retry." Candidate root holds
  `INCOMPLETE` + `build/` only; no `runtime/` and no `build.json`; marker text "Not an installation:
  configure/build/package must complete successfully."
- **F-03.6** Retry on that path: exit 1, "Candidate already exists; choose a new path. Existing
  installations are never replaced."
- **F-03.7** After every refusal/failure: worktree clean, submodule HEAD still `db1f382…`, no
  `_deps`/fetch content in the candidate, and the configure line keeps
  `-DFETCHCONTENT_FULLY_DISCONNECTED=ON -DFETCHCONTENT_UPDATES_DISCONNECTED=ON` with only the pinned
  submodule as ggml source. No dependency acquisition.

## F-04 — Argument validation — PASS (9/9)

All refusals exit 1 (argparse cases exit 2) **before** a candidate directory exists:

| Check | Message |
| --- | --- |
| hip `gfx900` | "Architecture 'gfx900' is not a Redrock hip target; choose ('gfx1201', 'gfx1101')." |
| cuda `80` | "Architecture '80' is not a Redrock cuda target; choose ('86',)." |
| `strata-ik2` + cuda 86 | "strata-ik2 candidates currently require HIP and gfx1201 (one R9700)." |
| `strata-ik2` + hip `gfx1101` | same refusal |
| `--engine nope`, missing `--backend`/`--arch`/`--candidate` | argparse, exit 2 |
| `--jobs 0`, `--jobs -3` | "--jobs must be positive." |
| candidate inside checkout / candidate containing checkout | "Candidate must be outside the source checkout and must not contain it." |
| existing candidate directory | "Candidate already exists; choose a new path…"; directory content untouched |
| `CMAKE_BUILD_TYPE`, `CXXFLAGS`, `CC`+`CXX`+`NVCC_ARCH` | "Unset ambient build overrides: <sorted names>. Select compilers with --cc, --cxx and --gpu-compiler."; no candidate created |

## F-05 — Strict-source gates — PASS (4/4)

- **F-05.1** Untracked `stray-untracked.txt`: `check` and `build` both exit 1, "Source is not clean:
  /workspace. Commit changes and move generated files outside the checkout."; no candidate created.
- **F-05.2** Modified tracked `README.md`: `build` exits 1 with the same message, no candidate.
- **F-05.3** Ignored file (`ignored-scratch.log`): `check` exits 1 — ignored build junk counts as
  dirty, as README §Build states.
- **F-05.4** After cleanup: `check` exits 0 and the worktree is clean; nothing was left behind.

## F-06 — Runtime qualification — OUT OF SCOPE

Compilation of a real candidate, serving, token-protocol execution and numerical/GPU qualification
need a Linux x86-64 machine with a ROCm (HIP) or CUDA toolkit and an R9700-class (`gfx1201`) GPU.
The Windows host has no toolchain and Docker cannot pass a GPU to those toolkits, so this case was
not attempted and is counted as `outOfScope`. Nothing else in F-01…F-05 depends on it.

## Environment notes for the next member

- The container clone must be created with `core.autocrlf=false` (`git -c core.autocrlf=false clone`
  plus `git config core.autocrlf false` in the clone). With the host default (`autocrlf=true`) the
  working tree is CRLF and the Linux container reports every file as modified, which makes all
  strict-source gates fail spuriously. Recorded in `docs/test-environment.md`.
- `git config --global user.email/user.name` inside the container is required for the F-01.7 pin
  fixture commit.
- Case F-03.5 needs `cmake` in the container (`apt-get install -y cmake`, version 3.31.6) plus
  executable compiler shims that exit 1; no real toolchain is installed or needed.
- Host additions: none. No ports, no services, no model downloads. Both temp candidates and the
  failing-shim candidate stayed under `/tmp` and were removed; the checkout and the clone ended clean
  (`check` exit 0).
