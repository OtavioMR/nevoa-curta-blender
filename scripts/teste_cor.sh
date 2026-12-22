#!/bin/bash
# aplica a correcao de cor do finalizar.py em quadros soltos: teste_cor.sh saida.jpg quadro.png ...
R="$(cd "$(dirname "$0")/.." && pwd -W 2>/dev/null || pwd)"; O="$1"; shift; D=$(mktemp -d); COR=$(python -c "
import re; s=open(r'$R/scripts/finalizar.py',encoding='utf-8').read(); print(re.sub(r'hqdn3d=[^,]*,','',re.search(r'COR = \"(.*?)\"\n', s).group(1)))")
for f in "$@"; do ffmpeg -hide_banner -loglevel error -y -i "$f" -filter_complex "[0:v]$COR,format=rgb24[v]" -map "[v]" -frames:v 1 "$D/$(basename "$f")" & done; wait
python "$R/scripts/folha.py" "$O" 2 960 "$D"/*.png; rm -r "$D"
