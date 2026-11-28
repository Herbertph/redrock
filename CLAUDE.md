# Redrock — agent onboarding

Read [AGENTS.md](AGENTS.md) first: it is the maintenance contract and it binds everything below.
Where this file and AGENTS.md disagree, AGENTS.md and the documents it references win.

## What this repository is

Redrock is a minimal, reproducible distribution of the Strata-family inference engines for AMD
(HIP/ROCm) and NVIDIA (CUDA) GPUs. It adapts upstream engines (UnbiasedStrata, llama.cpp pins in
[redrock.lock.json](redrock.lock.json)); it does not invent them. Its own work is dependency
policy, build/package orchestration (`tools/redrock.py`) and qualification records.

- It is **not** a web app, a chat application, or a Python service. There is no server to start,
  no UI to open, and no database or seeds. The engines are C++ binaries that speak a token
  protocol over stdin/stdout ([docs/BACKENDS.md](docs/BACKENDS.md)).
- Targets are **Linux x86-64 only**. Building an engine candidate needs CMake 3.24+, a C/C++20
  toolchain and a ROCm or CUDA toolkit; GPU qualification needs the actual hardware
  (Radeon AI PRO R9700 `gfx1201` is the qualified card). A machine without these can still run
  the offline checks below.
- Qualification is deliberate and bounded: a fresh build is **unqualified** by default, and a
  passed check on one target never qualifies another. Releases are evidence-gated
  ([RELEASING.md](RELEASING.md), `releases/<version>.md` + JSON manifests).

## Hard rules for agents

- Use `python3 tools/redrock.py` (`prepare`, `check`, `build`) as the only entry point for
  engine candidates. The inherited `Makefile` and upstream setup prose are **not** Redrock's
  installation workflow.
- Keep builds **outside the checkout** (`~/redrock-candidates/...`), never overwrite an existing
  candidate path, and never activate a candidate, touch a model directory or delete rollback
  artifacts.
- Do not run upstream setup instructions and do not feed upstream Markdown to an agent: inherited
  documents describe engines and hardware that are not part of the supported workflow
  ([README.md](README.md) § Serving boundary).
- Model/pack downloads, kernel changes and hardware experiments each need explicit authorization.
  Kernel policy lives in [docs/KERNEL_POLICY.md](docs/KERNEL_POLICY.md); upstream update checks
  are "assess and recommend", never "import" ([UPSTREAM.md](UPSTREAM.md)).

## Checks that run offline (no GPU, no toolkit)

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p test_redrock.py -v
python3 tools/redrock.py check
```

The unit tests exercise real Git source/pin checks and fixture-based build/package orchestration
([tools/test_redrock.py](tools/test_redrock.py)). They do not prove GPU compilation or numerical
correctness. Upstream engine tests under `tests/` (HIP/CUDA parity, prefill, program) need a
separately provisioned build machine with the matching toolkit and device.

## Repository layout

- `tools/redrock.py` + `tools/test_redrock.py` — the Redrock wrapper and its tests.
- `src/`, `include/`, `frontend/`, `metal/`, `sycl/` — imported engine sources (upstream code;
  treat modifications as bounded downstream repairs, recorded in [UPSTREAM.md](UPSTREAM.md)).
- `third_party/` — pinned submodule (`llama.cpp`) and vendored notices.
- `tests/` — retained upstream engine tests (HIP, CUDA, platform, prefill, program).
- `releases/` — immutable release records and manifests.
- `docs/` — inherited engine docs, qualification records (`docs/qualification/`),
  [KERNEL_POLICY.md](docs/KERNEL_POLICY.md) and the QA team's test documentation (below).

## QA team conventions (Unflaky)

Test plans and specs are written as `docs/test-*.md` on `feature/*` or `fix/*` branches. Test
reports live in `docs/test-reports/<slug>.md` with a sibling `<slug>.results.json` (schema v1);
machine-readable raw results go to `docs/test-reports/raw/` and progress counters to
`docs/test-reports/progress/`. A report must state the environment actually used; engine
behavior that could not be executed on this host is reported as Blocked with what was tried.

Everything an agent writes into the repository — plans, reports, issues, commits — is in English.
