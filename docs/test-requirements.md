# Test requirements — new full test cycle

Derived from `README.md`, `SPEC.md`, `docs/BACKENDS.md`, `UPSTREAM.md`, `AGENTS.md` and the
accepted limitations in `releases/1.0.0.md` / `docs/INKLING_MINI_HIP.md`. Each requirement is
verifiable offline on this host or in the Linux container, or is explicitly out of scope.

## RQ-1 Source and pin integrity (offline gates)

- RQ-1.1 `python3 tools/redrock.py prepare` initializes `third_party/llama.cpp` at exactly the
  pinned gitlink `db1f382bb25f9cc481893105dbead09c86a52f01`, never a branch head, never `--remote`.
- RQ-1.2 `prepare` refuses a checkout at another revision or with local changes.
- RQ-1.3 `check` performs the same identity/cleanliness gates offline and is idempotent.
- RQ-1.4 Untracked files or modified tracked sources make `check`/`build` refuse with an explicit
  message (strict-source policy per `AGENTS.md`).

## RQ-2 Candidate build discipline (argument validation; compilation itself out of scope)

- RQ-2.1 The entry point accepts only the documented targets: `strata`/`strata-poly` engines, HIP
  on `gfx1201`/`gfx1101`, CUDA on `86`, and `strata-ik2` HIP `gfx1201` only.
- RQ-2.2 Unsupported engine/backend/arch combinations are rejected before any candidate directory
  is created; no fallback or acquisition is triggered.
- RQ-2.3 Ambient `CMAKE_*`/`NVCC_*` and compiler-flag overrides are refused.
- RQ-2.4 On the host (Windows), `build` refuses with the documented Linux-only platform gate before
  any candidate work; in Linux, a missing toolkit produces a clean explicit failure and the
  `INCOMPLETE` marker semantics hold.

## RQ-3 Documentation truthfulness

- RQ-3.1 `docs/BACKENDS.md` documents every protocol verb that `README.md`, `frontend/engine.hpp`,
  `frontend/tests/fake-engine.py` and `UPSTREAM.md` cite it for (12 verbs: `GEN`, `GENI`, `T`,
  `DONE`, `INFO`, `READY`, `PP`, `RESUME`, `REUSED`, `STOP`, `QUIT`, `SAVE`, `RESTORE`, `VRAM`,
  `ERR`, `FATAL` — completeness judged against those citations; open issue #3).
- RQ-3.2 Retired inherited surfaces (`setup.sh`, `START-HERE.bat`, `polystrata.py --list-models`,
  `GET/POST /api/models*`) are absent from the supported workflow or clearly marked as inherited
  upstream history (open issue #4).
- RQ-3.3 README's serving-boundary statements match repo reality: the engines are not
  `llama-server`; the adapter `unbiased-strata` is not built or installed by the engine-only
  wrapper; `docs/BACKENDS.md` is retained as the protocol reference; `tools/qualify_inkling.py`
  does not download models or confer qualification.

## RQ-4 Offline suite health

- RQ-4.1 The full offline unit suite (100 tests on the documented container environment) passes
  with the single known exception of issue #5, deterministically.
- RQ-4.2 `tools/test_polystrata_names.py::test_nothing_is_left_to_rename` fails on a clean
  checkout of `main` (known defect, issue #5) and is tracked, not fixed by the team.
- RQ-4.3 Repeated runs show zero flaky tests (≥3 identical outcomes per suite).

## RQ-5 Frontend/UI surface

- RQ-5.1 The retained headless adapter ships an empty UI asset table (no web UI), per README
  §Serving; no mobile surface exists (recorded out of scope).
- RQ-5.2 The frontend fake-engine test suite passes in the container environment.

## RQ-6 Explicitly out of scope (physical dependency)

- RQ-6.1 Engine compilation, serving, runtime token-protocol execution and numerical/GPU
  qualification require a Linux x86-64 machine with a ROCm (HIP) or CUDA toolchain and an
  R9700-class GPU. Docker on this Windows host cannot provide GPU access for these toolchains.
- RQ-6.2 Model/pack acquisition and managed installation/serving integration are outside
  Redrock's boundary and out of scope for testing.

## Acceptance for the cycle

- Every planned case attempted; outcomes recorded honestly in progress, raw and results files.
- All three open issues retested against `main` with a clear open/fixed/partial verdict each.
- The consolidated report states totals, coverage, out-of-scope items with the hardware needed,
  and a release recommendation consistent with the evidence.
