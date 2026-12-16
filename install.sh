#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export UV_CACHE_DIR="${UV_CACHE_DIR:-/tmp/auditlens-uv}"
if [[ ! -d .venv ]]; then uv venv --python 3.12; fi
uv pip install -r backend/requirements.txt
(cd frontend && npm ci --cache /tmp/auditlens-npm)
