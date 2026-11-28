#!/usr/bin/env bash
# One-command reproducible suite runner for the documented Linux container (case AU-01).
#
# It performs, in order:
#   1. a fresh plain clone of this checkout outside the checkout (the checkout is a git worktree
#      whose .git pointer does not resolve inside Linux),
#   2. `git submodule update --init --checkout third_party/llama.cpp` and a check that the submodule
#      is at exactly the commit pinned in redrock.lock.json,
#   3. one `python:3.11-slim` container run that installs git + the pinned wheels from
#      tools/requirements.txt (--require-hashes) + gguf-py from the pinned submodule, then runs
#      docs/test-runner/automation-qa-run-suites.py,
#   4. a post-run check that the clone is still clean (the suite writes only to /tmp and to the
#      out-of-checkout log directory).
#
# All output (per-suite JSON + one verbose unittest log per suite run) stays outside the checkout:
#
#   bash docs/test-runner/automation-qa-container-suites.sh --out "$TMPDIR/au-out/run1"
#   bash docs/test-runner/automation-qa-container-suites.sh --out .../run2 --no-clone
#
# Exit status is the number of suite runs that did not pass (0 = every suite passed).
set -euo pipefail

usage() {
  sed -n '2,18p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
  cat <<'EOF'

Options:
  --out DIR        required; output directory outside the checkout (JSON + logs)
  --clone DIR      clone location (default: $LOCALAPPDATA/Temp/opencode/redrock-qa-clone)
  --repeat N       run every suite N times in the container (default 1)
  --timeout SEC    per-suite timeout inside the runner (default 900)
  --image IMAGE    container image (default python:3.11-slim)
  --no-clone       reuse the clone as it is (skip steps 1-2)
EOF
}

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
if [ -n "${LOCALAPPDATA:-}" ]; then
  DEFAULT_CLONE="$LOCALAPPDATA/Temp/opencode/redrock-qa-clone"
else
  DEFAULT_CLONE="${TMPDIR:-/tmp}/redrock-qa-clone"
fi
CLONE="$DEFAULT_CLONE"
OUT=""
REPEAT=1
TIMEOUT=900
IMAGE="python:3.11-slim"
DO_CLONE=1

while [ $# -gt 0 ]; do
  case "$1" in
    --out) OUT="$2"; shift 2 ;;
    --clone) CLONE="$2"; shift 2 ;;
    --repeat) REPEAT="$2"; shift 2 ;;
    --timeout) TIMEOUT="$2"; shift 2 ;;
    --image) IMAGE="$2"; shift 2 ;;
    --no-clone) DO_CLONE=0; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown option: $1" >&2; usage; exit 2 ;;
  esac
done

[ -n "$OUT" ] || { echo "--out is required" >&2; usage; exit 2; }

# Absolute out path, and refuse anything inside the checkout.
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
case "$OUT/" in
  "$REPO"/*) echo "out directory must be outside the checkout: $OUT" >&2; exit 2 ;;
esac

to_docker_path() {
  if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi
}

MOUNT_CLONE="$(to_docker_path "$CLONE")"
MOUNT_OUT="$(to_docker_path "$OUT")"

if [ "$DO_CLONE" = 1 ]; then
  echo "== clone $REPO -> $CLONE"
  rm -rf "$CLONE"
  git clone -q --no-hardlinks "$REPO" "$CLONE"
  echo "== submodule update (pinned gitlink)"
  git -C "$CLONE" submodule update -q --init --checkout third_party/llama.cpp
else
  [ -d "$CLONE/.git" ] || { echo "no clone at $CLONE (drop --no-clone)" >&2; exit 2; }
fi

PINNED="$(git -C "$REPO" ls-tree HEAD -- third_party/llama.cpp | awk '{print $3}')"
ACTUAL="$(git -C "$CLONE/third_party/llama.cpp" rev-parse HEAD)"
[ "$PINNED" = "$ACTUAL" ] || {
  echo "submodule is at $ACTUAL, pinned gitlink is $PINNED" >&2; exit 1
}
echo "== clone at $(git -C "$CLONE" rev-parse --short HEAD), submodule at $ACTUAL"

echo "== container run ($IMAGE, repeat=$REPEAT)"
set +e
MSYS_NO_PATHCONV=1 docker run --rm \
  -e PYTHONDONTWRITEBYTECODE=1 \
  -v "$MOUNT_CLONE:/workspace" \
  -v "$MOUNT_OUT:/out" \
  -w /workspace "$IMAGE" bash -c '
    set -e
    apt-get update -qq && apt-get install -y -qq git >/dev/null
    git config --global user.email qa@example.invalid
    git config --global user.name "QA Fixture"
    python -m pip install -q --require-hashes --only-binary=:all: --no-deps -r tools/requirements.txt
    python -m pip install -q ./third_party/llama.cpp/gguf-py
    python -V
    python docs/test-runner/automation-qa-run-suites.py --out /out/suites.json \
      --logdir /out/logs --repeat '"$REPEAT"' --timeout '"$TIMEOUT"'
  '
STATUS=$?
set -e
echo "== container exit status: $STATUS"

LEFT="$(git -C "$CLONE" status --porcelain | head -5)"
if [ -n "$LEFT" ]; then
  echo "WARNING: clone is not clean after the run:" >&2
  echo "$LEFT" >&2
else
  echo "== clone is clean after the run"
fi

echo "== results: $OUT/suites.json, logs: $OUT/logs"
exit "$STATUS"
