#!/usr/bin/env bash
# Rebuilds the generated base from the cached OSM extract + Copernicus DEM.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
"$ROOT/.venv/bin/python" "$ROOT/tools/build_base.py" "$@"
"$ROOT/.venv/bin/python" "$ROOT/tools/validate_jbrmap.py" "$ROOT/output/valle-nevado-prado.jbrmap"
cp "$ROOT/output/valle-nevado-prado.jbrmap" "$HOME/.config/Jibbers/Maps/valle-nevado-prado.jbrmap"
echo "Mapa copiado a ~/.config/Jibbers/Maps/valle-nevado-prado.jbrmap"
