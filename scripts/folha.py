"""Junta quadros numa folha com legendas. uso: python folha.py saida.jpg colunas largura imgs..."""
import sys, os
from PIL import Image, ImageDraw
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ims = [(os.path.basename(p)[:-4], Image.open(p)) for p in sys.argv[4:]]; ims = [(n, (i.point(lambda v: v / 257).convert("RGB") if i.mode.startswith("I") else i.convert("RGB")).resize((w, int(i.size[1] * w / i.size[0])))) for n, i in ims]; h = max(i.size[1] for _, i in ims); r = (len(ims) + c - 1) // c; S = Image.new("RGB", (c * (w + 4), r * (h + 4)))
for k, (n, i) in enumerate(ims): x, y = (k % c) * (w + 4), (k // c) * (h + 4); S.paste(i, (x, y)); ImageDraw.Draw(S).text((x + 6, y + 4), n, fill=(255, 220, 60))
S.save(o, quality=90); print(S.size)
