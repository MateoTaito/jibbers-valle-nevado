#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
UNITY="${UNITY:-$HOME/Unity/Hub/Editor/6000.3.12f1/Editor/Unity}"
PROJECT="$ROOT/UnityProject"
SCENE="$PROJECT/Assets/Scenes/valle-nevado-20_base.unity"
MAP="$HOME/.config/Jibbers/Maps/valle-nevado-20.jbrmap"

# Con argumentos se conserva el uso de línea de comandos de Unity, por ejemplo
# ./abrir-unity.sh -batchmode -executeMethod ... -quit -logFile ...
if [[ $# -gt 0 ]]; then
    exec "$UNITY" -projectPath "$PROJECT" "$@"
fi

# Sin argumentos se abre Valle Nevado 2.0 de forma explícita. Sin -openfile,
# Unity restauraría la última escena abierta (en este proyecto, Prado 1.8).
if [[ ! -f "$SCENE" ]]; then
    if [[ ! -f "$MAP" ]]; then
        echo "Falta el mapa instalado: $MAP" >&2
        exit 1
    fi
    mkdir -p "$PROJECT/Logs"
    echo "Generando la escena de Valle Nevado 2.0 (unos minutos la primera vez)..."
    if ! "$UNITY" -batchmode -nographics -quit -projectPath "$PROJECT" \
        -executeMethod ValleNevado.EditorTools.ValleNevadoTools.ImportValle20Batch \
        -logFile "$PROJECT/Logs/import-valle20.log"; then
        echo "No se pudo importar 2.0. Si Unity ya está abierto, ciérralo y repite; si no, revisa $PROJECT/Logs/import-valle20.log" >&2
        exit 1
    fi
    if [[ ! -f "$SCENE" ]]; then
        echo "La importación no creó $SCENE. Revisa $PROJECT/Logs/import-valle20.log" >&2
        exit 1
    fi
fi

exec "$UNITY" -openfile "$SCENE"
