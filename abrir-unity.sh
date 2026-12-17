#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
exec "$HOME/Unity/Hub/Editor/6000.3.12f1/Editor/Unity" -projectPath "$ROOT/UnityProject" "$@"
