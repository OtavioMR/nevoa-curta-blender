"""Baixa modelos (.blend + texturas) e texturas PBR do Poly Haven (CC0), com conferencia de md5.
uso: python baixar_polyhaven.py <pasta_assets> m:<id>:<res> t:<id>:<res> ..."""
import sys, os, json, hashlib, time, urllib.request, concurrent.futures as cf
sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "blender-asset-fetch/1.0"}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "AO": "ao", "Displacement": "disp"}
base = sys.argv[1]

def open_url(u, t=60):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t)

def plan(spec):
    kind, aid, res = spec.split(":")
    d = json.load(open_url(f"https://api.polyhaven.com/files/{aid}", 30))
    jobs = []
    if kind == "m":
        root = os.path.join(base, "modelos", aid)
        b = d["blend"][res]["blend"]
        jobs.append((b["url"], os.path.join(root, os.path.basename(b["url"])), b["md5"], b["size"]))
        for rel, f in b.get("include", {}).items():
            jobs.append((f["url"], os.path.join(root, *rel.split("/")), f["md5"], f["size"]))
    else:
        root = os.path.join(base, "texturas", aid)
        for k, short in MAPS.items():
            if k in d and res in d[k]:
                fmts = d[k][res]
                f = fmts.get("jpg") or fmts.get("png")
                jobs.append((f["url"], os.path.join(root, f"{aid}_{short}.{f['url'].rsplit('.',1)[1]}"), f["md5"], f["size"]))
    return jobs

def fetch(job):
    url, path, md5, size = job
    if os.path.exists(path) and os.path.getsize(path) == size:
        return size, None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(3):
        try:
            h = hashlib.md5()
            with open_url(url, 90) as r, open(path + ".part", "wb") as f:
                while True:
                    c = r.read(1 << 20)
                    if not c: break
                    h.update(c); f.write(c)
            if h.hexdigest() != md5:
                raise ValueError("md5 diferente")
            os.replace(path + ".part", path)
            return size, None
        except Exception as e:
            err = f"{os.path.basename(path)}: {e}"; time.sleep(1.5)
    return 0, err

t0 = time.time()
with cf.ThreadPoolExecutor(10) as ex:
    jobs = [j for js in ex.map(plan, sys.argv[2:]) for j in js]
print(f"{len(jobs)} arquivos, {sum(j[3] for j in jobs)/1e6:.0f} MB")
with cf.ThreadPoolExecutor(12) as ex:
    res = list(ex.map(fetch, jobs))
errs = [e for _, e in res if e]
print(f"ok {sum(s for s, _ in res)/1e6:.0f} MB em {time.time()-t0:.0f}s; erros: {len(errs)}"); print("\n".join(errs))
