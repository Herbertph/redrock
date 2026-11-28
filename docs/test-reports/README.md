# Test reports

Client-ready test reports produced by the Unflaky QA team.

- `<slug>.md` — the human-readable report: scope, environment actually used, per-case results,
  open issues and the release recommendation (`GO`, `GO WITH RESERVATIONS`, `NO-GO`).
- `<slug>.results.json` — the same result as data, schema v1 (`version`, `environment`,
  `recommendation`, `totals`, `coveragePercent`, `severity`). Written in the same commit as the
  report it mirrors; the two must always agree.

Subfolders:

- `raw/` — machine-readable results per member (`<member>-<slug>.json`).
- `progress/` — lightweight progress counters per member (`<member>.json`).

Only real, executed counts go into these files; work that could not run is reported as Blocked
with what was tried. All content is in English.
