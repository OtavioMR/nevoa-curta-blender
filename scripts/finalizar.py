"""Correcao de cor, brilho, grao, barras de cinema, titulo e som -> MP4. uso: python finalizar.py [saida.mp4]"""
import sys, os, subprocess, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *
OUT = sys.argv[1] if len(sys.argv) > 1 else f"{RAIZ}/final/Nevoa.mp4"; SEQ = f"{RAIZ}/render/seq"; shutil.rmtree(SEQ, ignore_errors=True); os.makedirs(SEQ); k = 0
for s in PLANOS:
    for f in range(PLANOS[s]["n"]):
        p = f"{RAIZ}/render/final/{s}/{f:04d}.png"
        if not os.path.exists(p): sys.exit(f"falta {p}")
        k += 1; os.link(p, f"{SEQ}/{k:05d}.png")
COR = "hqdn3d=0.9:0.7:2.6:2.2,format=gbrp12le,split[a][b];[b]curves=all='0/0 0.50/0 0.80/0.55 1/1',gblur=sigma=16:steps=2[g];[a][g]blend=all_mode=screen:all_opacity=0.50,curves=all='0/0 0.06/0.045 0.25/0.258 0.5/0.545 0.8/0.85 1/1',colorbalance=rs=-0.030:gs=0.004:bs=0.036:rm=0.012:bm=-0.006:rh=0.030:bh=-0.030,eq=saturation=1.07,vignette=angle=PI/5.4"
FG = f"[0:v]{COR},format=yuv444p,setsar=1[f];[1:v]format=yuv444p,setsar=1[t];[f][t]concat=n=2:v=1:a=0,noise=c0s=5:c0f=t+u,pad=1920:1080:0:138:black,fade=t=in:st=0:d=1.2,format=yuv420p[v];[2:a]volume=0.6dB,aresample=192000,alimiter=limit=0.80:level=false:attack=3:release=60,aresample=48000[s]"
c = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", f"{SEQ}/%05d.png", "-framerate", str(FPS), "-i", f"{RAIZ}/render/titulo/%04d.png", "-i", f"{RAIZ}/audio/trilha.wav", "-filter_complex", FG, "-map", "[v]", "-map", "[s]", "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", "-metadata", "title=NÉVOA", OUT]
subprocess.run(c, check=True); print("## pronto", OUT, round(os.path.getsize(OUT) / 1e6, 1), "MB")
