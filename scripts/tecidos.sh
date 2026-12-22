#!/bin/bash
# simula o tecido dos planos pedidos, 4 por vez
R="$(cd "$(dirname "$0")/.." && pwd -W 2>/dev/null || pwd)"; export R
printf '%s\n' "$@" | xargs -P 4 -I{} bash -c '"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python-exit-code 1 --python "$R/scripts/tecido.py" -- {} 2>&1 | grep -E "^##|Error|Traceback|File \""'
echo "FIM tecidos"
