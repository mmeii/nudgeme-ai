#!/usr/bin/env bash
set -euo pipefail

# The pinned dependencies need Python 3.11 or newer.
PYTHON=""
for candidate in python3 python3.15 python3.14 python3.13 python3.12 python3.11; do
  if "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    PYTHON="$candidate"
    break
  fi
done
if [ -z "$PYTHON" ]; then
  echo "Python 3.11 or newer is required. Install it (e.g. 'brew install python') and rerun." >&2
  exit 1
fi

"$PYTHON" -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from template. Remember to edit it with your secrets."
fi

echo "Setup complete. Activate the venv with 'source .venv/bin/activate' and run 'uvicorn app.main:app --reload'."
