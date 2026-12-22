"""Constroi o casaco, a meia-capa e o cinto do Bento, com caimento por simulacao de tecido.
uso: blender -b --factory-startup --python casaco.py -- base.blend saida.blend"""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=A[0], load_ui=False)
sc = bpy.context.scene; col = sc.collection
body = bpy.data.objects["Bento_corpo"]; rig = bpy.data.objects["Bento_rig"]
for m in body.modifiers: m.show_viewport = False
dg = bpy.context.evaluated_depsgraph_get()
me = body.evaluated_get(dg).to_mesh()
CO = np.array([v.co[:] for v in me.vertices]); FACES = [tuple(p.vertices) for p in me.polygons]
gi = {g.name: g.index for g in body.vertex_groups}
tg = gi["helper-tights"]
T = {v.index for v in body.data.vertices if any(g.group == tg and g.weight > .5 for g in v.groups)}
bones = [b.name for b in rig.data.bones]; bidx = {gi[n]: n for n in bones if n in gi}
W = {i: {bidx[g.group]: g.weight for g in body.data.vertices[i].groups if g.group in bidx and g.weight > 1e-4} for i in T}

# --- malha base: "tights" (corpo sem detalhes) -------------------------------------------------
bm = bmesh.new(); vm = {i: bm.verts.new(CO[i]) for i in T}
for f in FACES:
    if all(i in T for i in f):
        try: bm.faces.new([vm[i] for i in f])
        except ValueError: pass
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
col_bm = bm.copy()                                   # corpo inteiro = colisor

def cut(b, co, no):
    g = b.verts[:] + b.edges[:] + b.faces[:]
    bmesh.ops.bisect_plane(b, geom=g, plane_co=co, plane_no=no, clear_outer=True, dist=1e-5)
WAIST = 1.0
cut(bm, (0, 0, WAIST), (0, 0, -1))
cut(bm, (0, -.03, 1.592), (0, .25, 1))               # gola
for s, n in ((1, "l"), (-1, "r")):
    b = rig.data.bones["hand_" + n]; fa = rig.data.bones["lowerarm_" + n]
    d = (fa.tail_local - fa.head_local).normalized(); p = b.head_local + d * .012
    arm = [v for v in bm.verts if v.co.x * s > .30]
    geom = arm + [e for e in bm.edges if all(v.co.x * s > .30 for v in e.verts)] + [f for f in bm.faces if all(v.co.x * s > .30 for v in f.verts)]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=p, plane_no=d, clear_outer=True, dist=1e-5)
loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context="VERTS")
bm.normal_update()

def to_obj(b, name):
    m = bpy.data.meshes.new(name); b.to_mesh(m); o = bpy.data.objects.new(name, m); col.objects.link(o); return o
def subdiv(o, lv=1):
    md = o.modifiers.new("s", "SUBSURF"); md.levels = md.render_levels = lv; md.boundary_smooth = "PRESERVE_CORNERS"
    d = bpy.context.evaluated_depsgraph_get(); d.update(); nm = bpy.data.meshes.new_from_object(o.evaluated_get(d)); o.modifiers.remove(md); old = o.data; o.data = nm; bpy.data.meshes.remove(old)
top = to_obj(bm, "Bento_casaco"); subdiv(top)

# --- folga + alisamento ------------------------------------------------------------------------
bvh = BVHTree.FromBMesh(col_bm)
b = bmesh.new(); b.from_mesh(top.data); b.normal_update()
def belt(z): return math.exp(-((z - 1.075) / .035) ** 2)
def gap(c):
    ax = abs(c.x)
    if ax > .27: return .024 + .012 * math.exp(-((ax - .40) / .05) ** 2)      # manga, mais folga no cotovelo
    g = .030 if c.z < 1.45 else .020
    return g * (1 - .55 * belt(c.z))
for v in b.verts: v.co += v.normal * gap(v.co)
bd = {v for v in b.verts if v.is_boundary}
for _ in range(14):
    new = {}
    for v in b.verts:
        n = [e.other_vert(v).co for e in v.link_edges if (v not in bd) or (e.other_vert(v) in bd)]
        new[v] = v.co.lerp(sum(n, Vector()) / len(n), .5)
    for v, c in new.items():
        q, nn, _, d = bvh.find_nearest(c)
        mind = gap(c) * .8
        side = (c - q).dot(nn)
        v.co = c if side > mind else q + nn * mind

# --- saia: aneis abaixo da cintura, abrindo ------------------------------------------------------
edge = [e for e in b.edges if e.is_boundary and all(abs(v.co.z - WAIST) < .05 and abs(v.co.x) < .30 for v in e.verts)]
ring = {v for e in edge for v in e.verts}; cx, cy = 0.0, sum(v.co.y for v in ring) / len(ring)
print("## anel da cintura", len(ring))
N, DZ = 12, .031
rows = [sorted(ring, key=lambda v: math.atan2(v.co.y - cy, v.co.x - cx))]
cur = edge
for k in range(1, N + 1):
    r = bmesh.ops.extrude_edge_only(b, edges=cur); nv = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]; cur = [g for g in r["geom"] if isinstance(g, bmesh.types.BMEdge) and all(v in set(nv) for v in g.verts)]
    f0, f1 = 1 + .42 * ((k - 1) / N) ** .8, 1 + .42 * (k / N) ** .8
    for v in nv:
        v.co.x = cx + (v.co.x - cx) * f1 / f0; v.co.y = cy + (v.co.y - cy) * f1 / f0; v.co.z -= DZ
    rows.append(sorted(nv, key=lambda v: math.atan2(v.co.y - cy, v.co.x - cx)))
def center_col(sgn):                                  # coluna central, frente (-1) ou costas (+1)
    out = []
    for r in rows: out.append(min((v for v in r if (v.co.y - cy) * sgn > 0), key=lambda v: abs(v.co.x)))
    return out
split = []
for sgn, start in ((-1, 3), (1, 5)):
    c = center_col(sgn)
    for i in range(start, N):
        e = b.edges.get((c[i], c[i + 1]))
        if e: split.append(e)
bmesh.ops.split_edges(b, edges=split)
print("## fendas", len(split))
bmesh.ops.recalc_face_normals(b, faces=b.faces); b.normal_update()
b.to_mesh(top.data); b.free(); top.data.update()

# --- meia-capa: disco que cai sobre os ombros ----------------------------------------------------
tb = bmesh.new(); tb.from_mesh(top.data); tbvh = BVHTree.FromBMesh(tb)
NA, NR, R0, R1 = 112, 15, .092, .405
def surf(x, y):
    h = tbvh.ray_cast(Vector((x, y, 2.2)), Vector((0, 0, -1))); return h[0].z if h[0] else None
zs = [surf(math.cos(t) * (R0 + .01), math.sin(t) * (R0 + .01) + .012) for t in np.linspace(0, 6.28, 40)]
z0 = max(z for z in zs if z) + .012
cb = bmesh.new(); g = []
for i in range(NR + 1):
    r = R0 + (R1 - R0) * i / NR; row = []
    for j in range(NA):
        t = 2 * math.pi * j / NA
        x, y = math.cos(t) * r * 1.06, math.sin(t) * r * .92 + .012
        s = surf(x, y); z = z0 if i else max((s or z0) + .010, z0 - .035)
        row.append(cb.verts.new((x, y, z)))
    g.append(row)
for i in range(NR):
    for j in range(NA):
        cb.faces.new((g[i][j], g[i + 1][j], g[i + 1][(j + 1) % NA], g[i][(j + 1) % NA]))
# abertura na frente
fj = max(range(NA), key=lambda j: -g[NR][j].co.y)
bmesh.ops.split_edges(cb, edges=[cb.edges.get((g[i][fj], g[i + 1][fj])) for i in range(4, NR)])
cb.normal_update()
if sum(f.normal.z for f in cb.faces) < 0: bmesh.ops.reverse_faces(cb, faces=cb.faces)
cape = to_obj(cb, "Bento_capa")

# --- pesos dos ossos por proximidade --------------------------------------------------------------
idx = sorted(W); kd = kdtree.KDTree(len(idx))
for k, i in enumerate(idx): kd.insert(CO[i], k)
kd.balance()
def skin(o, zmin=None):
    vg = {n: o.vertex_groups.new(name=n) for n in bones}
    for v in o.data.vertices:
        c = v.co.copy()
        if zmin and c.z < zmin: c.z = zmin; c.x *= .8; c.y *= .8      # saia acompanha o quadril, nao as coxas
        acc = {}; tot = 0
        for _, k, d in kd.find_n(c, 6):
            w = 1 / (d + .004) ** 2; tot += w
            for n, x in W[idx[k]].items(): acc[n] = acc.get(n, 0) + w * x
        if zmin and v.co.z < zmin:
            for n in list(acc):
                if n.startswith(("thigh", "calf")): acc["pelvis"] = acc.get("pelvis", 0) + acc.pop(n)
        s = sum(acc.values())
        for n, x in acc.items():
            if x / s > .01: vg[n].add([v.index], x / s, "REPLACE")
skin(top, 1.01); skin(cape)

# --- simulacao de caimento -------------------------------------------------------------------------
cc = to_obj(col_bm, "colisor"); md = cc.modifiers.new("sd", "SUBSURF"); md.levels = 1
cl = cc.modifiers.new("col", "COLLISION"); cc.collision.thickness_outer = .006; cc.collision.thickness_inner = .02; cc.collision.cloth_friction = 12
def pin(o, fn, name="fixo"):
    vg = o.vertex_groups.new(name=name)
    for v in o.data.vertices:
        w = fn(v.co)
        if w > 0: vg.add([v.index], min(1, w), "REPLACE")
wr = {s: rig.data.bones["hand_" + n].head_local.copy() for s, n in ((1, "l"), (-1, "r"))}
def pin_top(c):
    w = max(0, min(1, (c.z - 1.47) / .05)) if abs(c.x) < .24 else 0
    d = min((c - p).length for p in wr.values()); w = max(w, 1 if d < .055 else 0)
    if abs(c.x) < .26: w = max(w, .85 * belt(c.z))
    return w
pin(top, pin_top); pin(cape, lambda c: 1 if math.hypot(c.x / 1.06, (c.y - .012) / .92) < .115 else 0)
def cloth(o, shrink, bend):
    m = o.modifiers.new("tecido", "CLOTH"); s = m.settings
    s.quality = 7; s.mass = .32; s.tension_stiffness = s.compression_stiffness = 28; s.shear_stiffness = 14; s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = 12; s.shear_damping = 8; s.bending_damping = .8; s.air_damping = 2.5
    s.vertex_group_mass = "fixo"; s.shrink_min = shrink
    c = m.collision_settings; c.collision_quality = 3; c.distance_min = .007; c.use_self_collision = True; c.self_distance_min = .006; c.self_friction = 6
    m.point_cache.frame_start = 1; m.point_cache.frame_end = 60
cloth(top, -.055, 1.2); cloth(cape, -.01, .8)
tc = top.modifiers.new("col", "COLLISION"); top.collision.thickness_outer = .006; top.collision.thickness_inner = .01
sc.frame_start, sc.frame_end = 1, 60; sc.gravity = (0, 0, -9.81)
import time; t0 = time.time()
for f in range(1, 47): sc.frame_set(f)
print("## simulacao %.0fs" % (time.time() - t0))
d = bpy.context.evaluated_depsgraph_get()
for o in (top, cape):
    ev = np.array([v.co[:] for v in o.evaluated_get(d).data.vertices])[:len(o.data.vertices)]
    old = np.array([v.co[:] for v in o.data.vertices]); mv = np.linalg.norm(ev - old, axis=1)
    print("##", o.name, "verts", len(ev), "moveu media %.3f max %.3f" % (mv.mean(), mv.max()), "z", ev[:, 2].min().round(3), ev[:, 2].max().round(3))
    for md in list(o.modifiers): o.modifiers.remove(md)
    if o is top:
        n = len(old); ed = np.array([e.vertices[:] for e in o.data.edges]); deg = np.bincount(ed.ravel(), minlength=n)[:, None]
        disp = ev - old; ln = np.linalg.norm(disp, axis=1, keepdims=True); disp = disp * np.minimum(1, .040 / np.maximum(ln, 1e-6)); sm = disp.copy()
        for _ in range(10):
            acc = np.zeros_like(sm); np.add.at(acc, ed[:, 0], sm[ed[:, 1]]); np.add.at(acc, ed[:, 1], sm[ed[:, 0]]); sm = .5 * sm + .5 * acc / deg
        k = np.clip((old[:, 2:3] - .93) / .07, 0, 1) if True else 1
        ev = np.where(old[:, 2:3] < 1.0, k * ev + (1 - k) * (old + sm), ev)
    o.data.vertices.foreach_set("co", ev.ravel()); o.data.update()
    for p in o.data.polygons: p.use_smooth = True
bpy.data.objects.remove(cc, do_unlink=True)
for m in body.modifiers: m.show_viewport = True
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=A[1])
