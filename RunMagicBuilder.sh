#!/usr/bin/env bash
set -e

PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$PROJECT_ROOT/Engine/Source/Programs/MagicBuilder/main.py" "$@"
