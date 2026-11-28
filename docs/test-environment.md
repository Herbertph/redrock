# Test environment — new full test cycle

Recorded by qa-manager on 2026-11-28 so the next member can reuse or restart it. All work is
offline/local; **no services, no ports, no daemons** are needed this cycle (nothing listens on any
port; never use Unflaky's port 4646).

## Host

- Windows 11, Git Bash (MSYS2), worktree checkout at
  `C:\Users\herbe\.unflaky\worktrees\redrock\new-full-test-cycle`.
- Python 3.12.10 as `python3`, 3.12.6 as `python`. Git 2.55.0.windows.5; `gh` authenticated as
  `Herbertph`. Repo: `Herbertph/redrock`.
- **No CMake, no make, no clang, no g++, no ROCm/CUDA toolkit, no GPU compute device.**
  ⇒ No compilation or serving on the host; those cases are out of scope (see plan).
- **Docker Desktop is RUNNING (engine 29.0.1)** — this is the primary execution environment.
  The repository has no Dockerfile/compose files; we use the stock `python:3.11-slim` image,
  which matches the project's conversion pins (CPython 3.11, Linux x86-64).

## Critical worktree caveat (why a temp clone)

This checkout is a git worktree; its `.git` file points by absolute Windows path to the main
folder's worktree admin dir, which does not resolve inside a Linux container (git fails with
`fatal: not a git repository`). Therefore container runs mount a **temporary plain clone**, kept
outside the checkout:

```sh
CLONE="$LOCALAPPDATA/Temp/opencode/redrock-qa-clone"
rm -rf "$CLONE"
git clone -q --no-hardlinks <checkout-path> "$CLONE"
git -C "$CLONE" submodule update -q --init --checkout third_party/llama.cpp   # network; pinned gitlink db1f382…
```

## The proven container recipe (qa-manager, executed 2026-11-28)

```sh
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/Users/herbe/AppData/Local/Temp/opencode/redrock-qa-clone:/workspace" \
  -w /workspace python:3.11-slim bash -c "
  apt-get update -qq && apt-get install -y -qq git
  git config --global user.email qa@example.invalid && git config --global user.name 'QA Fixture'
  python -m pip install -q --require-hashes --only-binary=:all: --no-deps -r tools/requirements.txt
  python -m pip install -q ./third_party/llama.cpp/gguf-py
  PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tools -p 'test_*.py'"
```

Notes on the recipe:

- `git config --global user.email/user.name` is required: build/package fixtures run `git commit`
  inside throwaway fixture repos.
- `tools/requirements.txt` (NumPy 2.3.4, regex 2025.11.3) is installed with `--require-hashes` —
  the container is exactly the pinned platform (CPython 3.11, Linux x86-64), so the documented
  offline-acquisition procedure applies.
- `gguf-py` comes from the pinned llama.cpp submodule source (needs PyYAML, pulled by pip).
- `MSYS_NO_PATHCONV=1` prevents Git Bash from mangling the `-v` mount path.
- The suite run only writes to `/tmp` inside the container; the mount stays clean
  (`--rm` removes the container; verify with `git status` on the clone afterwards).

## Proven baseline (real counts, qa-manager)

- Host (Windows, python 3.12): `python -m unittest discover -s tools -p test_redrock.py` →
  11 tests, 7 non-passes (documented Linux-only platform gate, `redrock.py:116`). Host is for
  documentation review and sanity only.
- **Container (full suite): `Ran 100 tests`, 99 passed, 1 failed** —
  `test_nothing_is_left_to_rename` = known open issue #5, reproducing on `main`.
  Nothing else fails. This is the cycle's baseline and target environment.

## Repository state

- Branch `feature/new-full-test-cycle` (based on `origin/main` @ `12489ff`), pushed.
- Open issues carried from the prior cycle: #3 (BACKENDS.md protocol), #4 (BACKENDS.md dead
  inherited surface), #5 (broken rename test) — all OPEN, all to be retested on `main`.
- Prior-cycle branch `feature/full-test-cycle` (PR #2) is open and NOT merged; this cycle is
  independent of it and based on `main` only.

## Rules for every member this cycle

- Run suite/container work per the recipe above; re-clone if your checkout changed and you need a
  fresh mount. Temp clones and container layers are disposable — recreate freely.
- No toolchains on the host, no model downloads, no services/ports. `PYTHONDONTWRITEBYTECODE=1`
  on all Python runs. Leave `git status` clean on the checkout.
- If you start anything (unlikely), record its PID/`docker` names here and stop it when done.
- Machine results: `docs/test-reports/raw/<member>-new-full-test-cycle.json`; progress counters:
  `docs/test-reports/progress/<member>.json`.

## functional-qa note (2026-11-28): LF clone for wrapper gate runs

The wrapper's `check`/`build` refuse any dirty tree, so the mounted clone must be LF:

```sh
git -c core.autocrlf=false clone -q --no-hardlinks <checkout-path> "$CLONE"
git -C "$CLONE" config core.autocrlf false && git -C "$CLONE" config core.eol lf
```

The host default is `core.autocrlf=true`; without this the Linux container sees every file as
modified and every strict-source gate fails spuriously. Run the container with `-i` when feeding the
script over stdin (`docker run --rm -i … bash -s < script.sh`), otherwise it produces no output.

Functional-qa used its own clone `C:/Users/herbe/AppData/Local/Temp/opencode/fqa-clone` (still
present, prepared at `db1f382…`, clean). No host additions, no ports, nothing left running. A local
image `fqa-py-git` (`python:3.11-slim` + git) exists for `--network none` runs; it is only a cache
layer, safe to remove.
