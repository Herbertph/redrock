# Functional test cases — full test cycle

Owner: `functional-qa`. Cycle: `full-test-cycle`. Branch: `feature/full-test-cycle`. Date: 2026-11-28.

Subject: Redrock at `42e5f5c` — the `tools/redrock.py` wrapper (prepare/check/build gates), its offline
unit suite `tools/test_redrock.py`, and the repository's own pin/release claims. Case IDs are the ones
assigned to `functional-qa` in `docs/test-plan.md`; requirements are from `docs/test-requirements.md`.

Host: Windows 11 / Git Bash / Python 3.12.10, no C/C++ toolchain, no GPU toolkit, no engine binary
(`docs/test-environment.md`). Every case below runs fully on this host; nothing here needs Linux.

Rules applied to every case:

- Wrapper commands run from the checkout root with `PYTHONDONTWRITEBYTECODE=1`.
- Any `--candidate` path is outside the checkout.
- A case passes only on the outcome the requirement states, not on "it raised something".
- "Leaves nothing behind" means `git status --porcelain --untracked-files=all --ignored` is unchanged
  (that is also the wrapper's own cleanliness gate, `redrock.py:35`).
- Where a case needs a checkout without the submodule or without other members' untracked files, a
  throwaway worktree or copy of the same commit is used so the shared checkout is not disturbed.

---

## F-01 — Offline wrapper unit suite (`tools/test_redrock.py`)

**Requirement:** R6.1 (every `tools/test_*.py` suite executes deterministically; every non-pass reflects
the documented Linux-only platform boundary) and R6.2 (test runs leave the checkout clean).

**Preconditions:** submodule initialized at the pinned gitlink; checkout unchanged by the run.

**Steps**

1. `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools -p test_redrock.py -v`
2. Record the per-test outcome of all 11 tests (`ok` / `FAIL` / `ERROR`) and the summary line.
3. For each non-passing test, trace the failure to its source line and classify it: platform boundary,
   test-code problem, or product defect.
4. Re-run the same command and diff the outcome set.
5. `git status --porcelain --untracked-files=all --ignored` and a `__pycache__` search inside the
   checkout.

**Expected**

- The suite executes on Python 3.12.10 without import or fixture errors.
- The 4 gate tests that never reach a build (dirty dependency/lock mismatch, existing installation,
  missing toolchain, unsupported architecture) pass; the 7 fixture-build tests fail through the
  Linux-only gate at `redrock.py:116` with `RuntimeError: This bootstrap supports Linux x86-64 build
  recipes only.` — i.e. failures that match the platform boundary and name it, not silent errors.
- Same outcomes on the repeat run.
- No bytecode, no temp fixture and no other artifact inside the checkout.

---

## F-02 — `check` on a checkout without the submodule

**Requirement:** R1.3 (with the dependency missing, `check` fails with an explicit instruction instead
of acquiring anything) and R1.1 (exit status reflects the outcome).

**Preconditions:** a checkout at the same commit whose `third_party/llama.cpp` is uninitialized (empty
directory, no `.git` inside it).

**Steps**

1. In that checkout: `PYTHONDONTWRITEBYTECODE=1 python3 tools/redrock.py check`; record stdout, stderr
   and exit status.
2. Confirm `third_party/llama.cpp` is still empty (nothing was cloned or fetched).
3. Confirm the checkout's `git status --porcelain --untracked-files=all --ignored` is unchanged and no
   new file/directory appeared.

**Expected**

- `redrock: Dependency is missing; run python3 tools/redrock.py prepare explicitly (network required).`
- A non-zero exit status (failure status, per R1.1; the wrapper reports every refusal through
  `parser.exit(1, …)`, `redrock.py:200`).
- Nothing acquired, nothing written.

---

## F-03 — `prepare` then `check` again on a prepared checkout

**Requirement:** R1.2 (prepare initializes at the committed gitlink only, is repeatable on a ready
checkout without moving the dependency) and R1.1 (identity/cleanliness gates pass offline).

**Preconditions:** a clean checkout (no modified, untracked or ignored file — the gate counts all three,
`redrock.py:35`) with the submodule already initialized at the pinned gitlink.

**Steps**

1. `PYTHONDONTWRITEBYTECODE=1 python3 tools/redrock.py prepare`; record output and exit status.
2. `PYTHONDONTWRITEBYTECODE=1 python3 tools/redrock.py check`; record output and exit status.
3. `git submodule status` and `git -C third_party/llama.cpp rev-parse HEAD` — must still be
   `db1f382bb25f9cc481893105dbead09c86a52f01`.
4. Confirm the check JSON reports the pinned `sources` block and the commit under test.
5. Negative control for the same gate: run `prepare`/`check` on a checkout that is *not* clean and
   confirm they refuse with `Source is not clean` (exit 1) rather than proceeding.
6. Confirm the working tree is still clean afterwards.

**Expected**

- `prepare`: `Pinned dependency is ready. Build does not acquire dependencies.`, exit 0, no
  `git submodule update` executed for an already-ready dependency.
- `check`: exit 0, JSON with `redrock_commit` = HEAD and the five `redrock.lock.json` source entries.
- Dependency head unchanged; dirty checkout refused; nothing written.

---

## F-04 — `build` is refused on a non-Linux host

**Requirement:** R2.1 (candidates are built only on Linux x86-64; any other platform is refused before
any directory is created).

**Preconditions:** clean checkout, candidate path outside the checkout and absent.

**Steps**

1. `PYTHONDONTWRITEBYTECODE=1 python3 tools/redrock.py build --engine strata --backend hip
   --arch gfx1201 --candidate <path outside the checkout>`; record stderr and exit status.
2. Confirm the candidate directory does not exist (not even empty).
3. Confirm `git status --porcelain --untracked-files=all --ignored` is unchanged (no `INCOMPLETE`
   marker, no build directory, no writes anywhere in the checkout).

**Expected**

- `redrock: This bootstrap supports Linux x86-64 build recipes only.` on stderr, exit 1.
- Candidate directory absent; checkout unchanged.

---

## F-05 — README pins match `redrock.lock.json`

**Requirement:** R3.1 (`redrock.lock.json` is the single source of pins; the hashes quoted in
`README.md` match it exactly).

**Steps**

1. Read the three pins from `redrock.lock.json`: `unbiased_strata.commit`, `llama_cpp.commit`,
   `rdna4_comparison.commit`.
2. Read `README.md` in full (UTF-8) and check each pin is quoted verbatim.
3. Extract every 40-hex token from `README.md` and check it appears somewhere in the lock file, so a
   stale pin is not hidden next to a correct one.
4. Confirm the quoted context describes the right artefact (engine baseline, llama.cpp/ggml, RDNA4
   comparison head).

**Pass criterion:** all three hashes equal their lock entry exactly, and README quotes no pin the lock
does not contain.

---

## F-06 — Release records exist and internal links resolve

**Requirement:** R3.2 (release records exist; internal links across README/AGENTS/CLAUDE/docs resolve).

**Steps**

1. `ls releases/` — `1.0.0.md` and `1.0.0.json` present, non-empty; open `1.0.0.json` and confirm it
   parses and carries the expected record keys.
2. Extract every markdown link target `](…)` in `README.md`, `AGENTS.md`, `CLAUDE.md` that starts with
   `releases/` or `docs/`; strip any `#fragment`; resolve each against the repository.
3. Also resolve the `docs/…` / `releases/…` paths those files name in backticks (not links).
4. For the three links that carry an anchor (`docs/HOW_IT_WORKS.md#credits`, `#license`,
   `releases/1.0.0.md#repaired-rocr`), confirm the heading exists in the target.

**Pass criterion:** both release records exist and every internal link resolves; no broken link, no
missing anchor, no dangling backticked path.

---

## Out of scope for these cases

Engine compilation, GPU qualification, serving/protocol runtime and model acquisition need Linux,
a vendor toolkit and model inputs; they belong to `api-qa` (A-04) and are recorded there as blocked.
No UI/mobile surface exists (`mobile-qa`, M-01).
