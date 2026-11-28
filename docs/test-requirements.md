# Requirements under test — full test cycle

What the repository claims, expressed as the verifiable requirements this cycle checks. Sources:
`README.md`, `AGENTS.md`, `redrock.lock.json`, `RELEASING.md`, `docs/BACKENDS.md`, `docs/KERNEL_POLICY.md`.

## R1 Wrapper identity gates

- R1.1 `python3 tools/redrock.py check` verifies submodule gitlink vs `redrock.lock.json` and refuses a checkout at another revision or with local changes — offline, with exit status reflecting the outcome.
- R1.2 `prepare` initializes the submodule at the committed gitlink only, never at a branch head, refuses `--remote`, and is repeatable on a ready checkout without moving the dependency.
- R1.3 With the dependency missing, `check` fails with an explicit instruction instead of acquiring anything.

## R2 Build orchestration boundaries

- R2.1 Candidates are built only for Linux x86-64 hosts; any other platform is refused before any directory is created.
- R2.2 Only the three documented selections are accepted: `strata` (pack engine), `strata-poly` (GGUF), `strata-ik2` (HIP/gfx1201 only); unsupported backend/architecture combinations fail without fallback or candidate creation.
- R2.3 Missing toolchain fails without acquiring dependencies or creating a candidate.
- R2.4 Ambient `CMAKE_*`/`NVCC_*` overrides are refused; the recorded build environment is a fixed allowlist.
- R2.5 Existing installations, rollback artifacts and model directories are never touched by wrapper runs.
- R2.6 Failed builds leave an `INCOMPLETE` marker; complete candidates are never auto-qualified.

## R3 Dependency pins and provenance

- R3.1 `redrock.lock.json` is the single source of pins; the hashes quoted in `README.md` (engine baseline `9f75192…`, llama.cpp `db1f382…`, RDNA4 head `e128da0…`) match it exactly.
- R3.2 Release records (`releases/1.0.0.md` + JSON) exist, are internally consistent with README claims, and internal links across README/AGENTS/CLAUDE/docs resolve.

## R4 Engine protocol documentation

- R4.1 The stdin/stdout token protocol documented in `docs/BACKENDS.md` (commands `GEN`, `BGEN`, `STOP`, `QUIT`, `SAVE`, `RESTORE`, `VRAM`; responses `INFO`, `READY`, `T`, `PP`, `DONE`, `ERR`, `FATAL`) is consistent with `PLAN.md` and present in the retained adapter/engine source.
- R4.2 The headless adapter exposes OpenAI-style `/v1/chat/completions`, `/v1/models`, `/health` as documented.
- R4.3 Runtime protocol behavior is executable only on a provisioned Linux+GPU machine; on other hosts it is documented as blocked, never faked.

## R5 No UI/mobile surface

- R5.1 The distribution ships no UI: empty UI asset table, no web/app packaging; "out of scope" is the correct verdict for mobile/UI testing.

## R6 Suite health

- R6.1 All `tools/test_*.py` suites execute deterministically on a supported host; on this Windows host, outcomes are stable across repeated runs and every non-pass reflects the documented Linux-only platform boundary or a filed defect.
- R6.2 Test runs leave the checkout clean.
