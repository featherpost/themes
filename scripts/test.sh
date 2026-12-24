#!/usr/bin/env bash
# Every test a pull request must pass. Usage: scripts/test.sh [THEME ...]
# Default: every theme. FPOST_THEME names another fpost-theme binary.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
kit=${FPOST_THEME:-fpost-theme}
if ! command -v "$kit" >/dev/null; then
  echo "error: $kit not found; run scripts/install-kit.sh" >&2
  exit 2
fi
if [ $# -eq 0 ]; then
  for dir in themes/*/; do set -- "$@" "$(basename "$dir")"; done
fi
failed=0
python3 -m unittest discover -s tests || failed=1
python3 scripts/check_repo.py "$@" || failed=1
python3 scripts/check_conventions.py "$@" || failed=1
python3 scripts/build_store.py --check || failed=1
python3 scripts/check_security.py "$@" || failed=1
for theme in "$@"; do
  if "$kit" check --strict "themes/$theme"; then
    FPOST_THEME=$kit python3 scripts/check_rendered.py "$theme" || failed=1
  else
    failed=1
  fi
done
if [ $failed -ne 0 ]; then
  echo "FAILED" >&2
  exit 1
fi
echo "All tests passed"
