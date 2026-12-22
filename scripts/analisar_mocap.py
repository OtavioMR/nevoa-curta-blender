"""Le os BVH da CMU e mede: velocidade, passos, ciclo e direcao. So numpy."""
import sys, os, glob, numpy as np
sys.stdout.reconfigure(encoding="utf-8")

def read_bvh(path):
    toks = open(path).read().split()
    names, parents, offs, chans = [], [], [], []
    i, stack = 1, []
    while toks[i] != "MOTION":
        t = toks[i]
        if t in ("ROOT", "JOINT"):
            names.append(toks[i+1]); parents.append(stack[-1] if stack else -1); chans.append([]); i += 2
            cur = len(names) - 1
        elif t == "End":
            names.append(names[cur] + "_end"); parents.append(cur); chans.append([]); cur = len(names) - 1; i += 2
        elif t == "{": stack.append(cur); i += 1
        elif t == "}": stack.pop(); cur = stack[-1] if stack else -1; i += 1
        elif t == "OFFSET": offs.append([float(x) for x in toks[i+1:i+4]]); i += 4
        elif t == "CHANNELS": n = int(toks[i+1]); chans[cur] = toks[i+2:i+2+n]; i += 2 + n
        else: raise ValueError(t)
    nf = int(toks[i+2]); ft = float(toks[i+5])
    data = np.array(toks[i+6:], float).reshape(nf, -1)
    return names, parents, np.array(offs), chans, data, ft

def rot(axis, deg):
    a = np.radians(deg); c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a)
    m = {"X": [o,z,z, z,c,-s, z,s,c], "Y": [c,z,s, z,o,z, -s,z,c], "Z": [c,-s,z, s,c,z, z,z,o]}[axis]
    return np.stack(m, -1).reshape(-1, 3, 3)

def fk(b):
    names, par, off, ch, data, ft = b
    F = len(data); G = np.zeros((F, len(names), 3, 3)); P = np.zeros((F, len(names), 3)); k = 0
    for j in range(len(names)):
        R = np.tile(np.eye(3), (F, 1, 1)); t = np.tile(off[j], (F, 1))
        for c in ch[j]:
            v = data[:, k]; k += 1
            if c.endswith("position"): t[:, "XYZ".index(c[0])] = v if par[j] < 0 else t[:, "XYZ".index(c[0])] + v
            else: R = R @ rot(c[0], v)
        if par[j] < 0: G[:, j], P[:, j] = R, t
        else:
            p = par[j]; G[:, j] = G[:, p] @ R; P[:, j] = P[:, p] + np.einsum("fij,fj->fi", G[:, p], t)
    return G, P

if __name__ == "__main__":
    d = sys.argv[1]; first = True
    for f in sorted(glob.glob(os.path.join(d, "*.bvh"))):
        b = read_bvh(f); names = b[0]; G, P = fk(b); ft = b[5]
        if first:
            print("juntas:", [n for n in names if not n.endswith("_end")]); first = False
        ix = {n: i for i, n in enumerate(names)}
        P = P[1:]                                 # quadro 0 = pose T
        leg = np.linalg.norm(b[2][ix["LeftLeg"]]) + np.linalg.norm(b[2][ix["LeftFoot"]])
        sc = 0.86 / leg                           # perna de ~0,86 m
        hip = P[:, ix["Hips"]] * sc; T = len(hip) * ft
        v = np.linalg.norm(np.gradient(hip[:, [0, 2]], ft, axis=0), axis=1)
        ang = np.unwrap(np.arctan2(*(np.gradient(hip[:, [0, 2]], axis=0).T)))
        L = P[:, ix["LeftToeBase"], 1] * sc; Rr = P[:, ix["RightToeBase"], 1] * sc
        dlr = ((P[:, ix["LeftFoot"]] - P[:, ix["RightFoot"]])[:, [0, 2]] * np.gradient(hip[:, [0, 2]], ft, axis=0)).sum(1) * sc / np.maximum(v, .1)
        zc = np.where((dlr[:-1] < 0) & (dlr[1:] >= 0))[0]
        cyc = np.diff(zc) * ft
        print(f"{os.path.basename(f):10s} {T:4.2f}s  vel media {v.mean():4.2f} m/s (min {v.min():.2f} max {v.max():.2f})  ciclos {np.round(cyc,2)}  curva {np.degrees(ang[-5]-ang[5]):6.0f} graus  pe esq min {L.min():.2f}")
