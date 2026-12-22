"""Acabamento do Bento: materiais, cinto, bolsa, botoes, barba de fios, lampiao.
uso: blender -b --factory-startup --python personagem_final.py -- casaco.blend bento.blend pasta_assets"""
import bpy, bmesh, sys, os, math, random, numpy as np
from mathutils import Vector, Matrix, kdtree, noise
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=A[0], load_ui=False)
AS = A[2]; TX = os.path.join(AS, "texturas"); random.seed(7); rng = np.random.default_rng(7)
O = bpy.data.objects; sc = bpy.context.scene
body, rig, coat, cape = O["Bento_corpo"], O["Bento_rig"], O["Bento_casaco"], O["Bento_capa"]
part = {k: next(o for o in O if k in o.name) for k in ("high-poly", "eyebrow", "eyelashes", "teeth", "tongue", "cargo", "boots", "hood", "beard")}
for k, n in (("high-poly", "Bento_olhos"), ("eyebrow", "Bento_sobrancelhas"), ("eyelashes", "Bento_cilios"), ("teeth", "Bento_dentes"), ("tongue", "Bento_lingua"), ("cargo", "Bento_calca"), ("boots", "Bento_botas"), ("hood", "Bento_capuz"), ("beard", "Bento_barba_base")): part[k].name = n
bones = [b.name for b in rig.data.bones]

def rest_attr(o):
    a = o.data.attributes.get("rest") or o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", np.array([v.co[:] for v in o.data.vertices], np.float32).ravel())

# ---------------------------------------------------------------- materiais
class N:
    """atalho para montar nos"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.n("ShaderNodeOutputMaterial"); s.b = s.n("ShaderNodeBsdfPrincipled"); s.l(s.b.outputs[0], s.out.inputs[0])
    def n(s, t, **k):
        x = s.t.nodes.new(t)
        for a, v in k.items(): setattr(x, a, v)
        return x
    def l(s, a, b): s.t.links.new(a, b)
    def math(s, op, a, b=0.0, c=None, clamp=False):
        x = s.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if hasattr(v, "links"): s.l(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        x = s.n("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for sock, v in ((x.inputs[0], f), (x.inputs[6], a), (x.inputs[7], b)):
            if hasattr(v, "links"): s.l(v, sock)
            else: sock.default_value = v if not isinstance(v, tuple) else (*v, 1)[:4]
        return x.outputs[2]
    def ramp(s, f, stops):
        x = s.n("ShaderNodeValToRGB"); s.l(f, x.inputs[0]); e = x.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for i, (p, c) in enumerate(stops): e[i].position = p; e[i].color = (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        return x.outputs[0]
    def noise(s, vec, scale, detail=6, rough=.55, dist=0):
        x = s.n("ShaderNodeTexNoise"); s.l(vec, x.inputs["Vector"]); x.inputs["Scale"].default_value = scale; x.inputs["Detail"].default_value = detail; x.inputs["Roughness"].default_value = rough; x.inputs["Distortion"].default_value = dist
        return x.outputs["Fac"] if "Fac" in x.outputs else x.outputs[0]
    def img(s, path, vec=None, data=False, box=None):
        im = path if not isinstance(path, str) else bpy.data.images.load(path, check_existing=True)
        if data: im.colorspace_settings.name = "Non-Color"
        x = s.n("ShaderNodeTexImage"); x.image = im
        if box is not None: x.projection = "BOX"; x.projection_blend = box
        if vec is not None: s.l(vec, x.inputs[0])
        return x.outputs[0]
    def scale(s, vec, k):
        x = s.n("ShaderNodeMapping"); s.l(vec, x.inputs[0]); x.inputs["Scale"].default_value = (k, k, k) if not isinstance(k, tuple) else k
        return x.outputs[0]
def shrink(im, px):
    if im and im.size[0] > px: im.scale(px, px)
    return im

def oilskin(name, base, uvnormal=None, hem=None, seams=True):
    s = N(name); at = s.n("ShaderNodeAttribute", attribute_name="rest"); P = at.outputs["Vector"]
    sep = s.n("ShaderNodeSeparateXYZ"); s.l(P, sep.inputs[0]); X, Y, Z = sep.outputs
    big, mid, fine = s.noise(P, 4.5, 5), s.noise(P, 17, 8, .62), s.noise(P, 70, 4)
    dark = tuple(c * .42 for c in base); lite = tuple(min(1, c * 1.35 + .012) for c in base)
    c = s.mix(s.ramp(big, [(.30, 0), (.72, 1)]), dark, base)
    c = s.mix(s.math("MULTIPLY", s.ramp(mid, [(.45, 0), (.75, 1)]), .55), c, lite)
    scuff = s.ramp(s.noise(s.scale(P, (1, 1, .35)), 38, 6, .7), [(.60, 0), (.72, 1)])
    c = s.mix(s.math("MULTIPLY", scuff, .30), c, tuple(min(1, x * 1.9 + .03) for x in base))
    mud = None
    if hem:
        h = s.math("SUBTRACT", 1, s.math("DIVIDE", s.math("SUBTRACT", Z, hem[0]), hem[1]), clamp=True)
        mud = s.math("MULTIPLY", s.math("POWER", h, 1.4), s.ramp(mid, [(.32, 0), (.56, 1)]), clamp=True)
        c = s.mix(mud, c, (.020, .012, .007))
    s.l(c, s.b.inputs["Base Color"])
    rg = s.math("ADD", .45, s.math("MULTIPLY", mid, .36))
    if mud is not None: rg = s.math("ADD", rg, s.math("MULTIPLY", mud, .12), clamp=True)
    s.l(rg, s.b.inputs["Roughness"]); s.b.inputs["Specular IOR Level"].default_value = .45
    s.b.inputs["Coat Weight"].default_value = .10; s.b.inputs["Coat Roughness"].default_value = .28
    s.b.inputs["Sheen Weight"].default_value = .10; s.b.inputs["Sheen Roughness"].default_value = .5
    nrm = None
    if uvnormal is not None:
        nm = s.n("ShaderNodeNormalMap"); nm.inputs[0].default_value = .9; s.l(s.img(uvnormal, data=True), nm.inputs[1]); nrm = nm.outputs[0]
    weave = s.img(os.path.join(TX, "denim_fabric_05", "denim_fabric_05_nor.jpg"), s.scale(P, 9.0), data=True, box=.25)
    wv = s.n("ShaderNodeSeparateColor"); s.l(weave, wv.inputs[0])
    hgt = s.math("ADD", s.math("MULTIPLY", mid, .55), s.math("MULTIPLY", s.noise(s.scale(P, (1, 1, .22)), 26, 5, .6), .9))
    hgt = s.math("ADD", hgt, s.math("MULTIPLY", wv.outputs[0], .10))
    if seams:                                          # vista do casaco: faixa central + pespontos
        front = s.math("LESS_THAN", Y, -.02); ax = s.math("ABSOLUTE", X)
        band = s.math("MULTIPLY", front, s.math("LESS_THAN", ax, .021))
        st = s.math("MULTIPLY", s.math("LESS_THAN", s.math("ABSOLUTE", s.math("SUBTRACT", ax, .017)), .0011), s.math("GREATER_THAN", s.math("FRACT", s.math("MULTIPLY", Z, 130)), .4))
        hgt = s.math("ADD", hgt, s.math("SUBTRACT", s.math("MULTIPLY", band, .55), s.math("MULTIPLY", s.math("MULTIPLY", st, front), .6)))
    bp = s.n("ShaderNodeBump"); bp.inputs["Strength"].default_value = .55; bp.inputs["Distance"].default_value = .006; s.l(hgt, bp.inputs["Height"])
    if nrm is not None: s.l(nrm, bp.inputs["Normal"])
    s.l(bp.outputs[0], s.b.inputs["Normal"]); return s.m

OCRE = (.42, .205, .040)
hoodmat = part["hood"].material_slots[0].material
hn = next(n.image for n in hoodmat.node_tree.nodes if n.type == "TEX_IMAGE" and "normal" in n.image.name.lower()); shrink(hn, 2048)
def setmat(o, *ms):
    o.data.materials.clear()
    for m in ms: o.data.materials.append(m)
M_coat = oilskin("Bento_encerado", OCRE, hem=(.59, .34)); M_cape = oilskin("Bento_encerado_capa", tuple(c * .92 for c in OCRE), seams=False)
M_hood = oilskin("Bento_encerado_capuz", tuple(c * .88 for c in OCRE), uvnormal=hn, seams=False)
kb_ = body.data.shape_keys.key_blocks; pele = np.array([q.co[:] for q in kb_[0].data])
for kk in kb_[1:]:
    if kk.value: pele += (np.array([q.co[:] for q in kk.data]) - np.array([q.co[:] for q in kk.relative_key.data])) * kk.value
pf = [tuple(q.vertices) for q in body.data.polygons if max(q.vertices) < 13380 and pele[q.vertices[0]][2] > 1.55]; pbvh = BVHTree.FromPolygons([Vector(c) for c in pele], pf); hd_ = part["hood"].data
hv = np.array([v.co[:] for v in hd_.vertices]); he = np.array([e.vertices[:] for e in hd_.edges]); dg_ = np.bincount(he.ravel(), minlength=len(hv))[:, None]; hc_ = np.array([0, -.004, 1.762]); d_ = hv - hc_; r_ = np.linalg.norm(d_, axis=1); lim_ = .106; k_ = np.clip((hv[:, 1] + .045) / .07, 0, 1) * np.clip((hv[:, 2] - 1.67) / .07, 0, 1); k_ = k_ * k_ * (3 - 2 * k_)
novo = np.where(r_ > lim_, lim_ + (r_ - lim_) * .12, r_); alvo_ = hv + (hc_ + d_ * (novo / r_)[:, None] - hv) * k_[:, None]
for _ in range(12):
    ac_ = np.zeros_like(alvo_); np.add.at(ac_, he[:, 0], alvo_[he[:, 1]]); np.add.at(ac_, he[:, 1], alvo_[he[:, 0]]); alvo_ = alvo_ + (ac_ / dg_ - alvo_) * .5 * k_[:, None]
    for i in np.flatnonzero(k_ > .02):
        q_, n_, _, _d = pbvh.find_nearest(Vector(alvo_[i]))
        if q_ is not None and (Vector(alvo_[i]) - q_).dot(n_) < .010: alvo_[i] = q_ + n_ * .010
hd_.vertices.foreach_set("co", alvo_.astype(np.float32).ravel()); print("## capuz recolhido ate %.3f m" % np.linalg.norm(alvo_ - hv, axis=1).max())
for o in (coat, cape, part["hood"], part["cargo"], part["boots"]): rest_attr(o)
ey = part["high-poly"]; EV = np.array([v.co[:] for v in ey.data.vertices]); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT"); ctr = {}
for s_, m_ in (("l", EV[:, 0] > 0), ("r", EV[:, 0] < 0)):
    c_ = (EV[m_].max(0) + EV[m_].min(0)) / 2; ctr[s_] = m_; b_ = rig.data.edit_bones.new("eye_" + s_); b_.head = Vector(c_); b_.tail = Vector(c_) + Vector((0, -.03, 0)); b_.parent = rig.data.edit_bones["head"]; b_.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT"); [ey.vertex_groups.remove(g_) for g_ in list(ey.vertex_groups)]
for s_, m_ in ctr.items(): ey.vertex_groups.new(name="eye_" + s_).add([int(i) for i in np.flatnonzero(m_)], 1, "REPLACE")
print("## olhos", {k: int(m.sum()) for k, m in ctr.items()}, [m.type for m in ey.modifiers])
setmat(coat, M_coat); setmat(cape, M_cape); setmat(part["hood"], M_hood)

def leather(name, base, rough=.45, mud=None, tex=None):
    s = N(name); at = s.n("ShaderNodeAttribute", attribute_name="rest"); P = at.outputs["Vector"]
    c0 = s.img(tex) if tex is not None else s.img(os.path.join(TX, "brown_leather", "brown_leather_diff.jpg"), s.scale(P, 5), box=.3)
    c = s.mix(1.0, c0, base, "MULTIPLY"); n1 = s.noise(P, 30, 6)
    r = s.math("ADD", rough, s.math("MULTIPLY", s.math("SUBTRACT", n1, .5), .35))
    if mud:
        sep = s.n("ShaderNodeSeparateXYZ"); s.l(P, sep.inputs[0])
        h = s.math("SUBTRACT", 1, s.math("DIVIDE", sep.outputs[2], mud), clamp=True); k = s.math("MULTIPLY", h, s.ramp(n1, [(.30, 0), (.5, 1)]), clamp=True)
        c = s.mix(k, c, (.030, .019, .011)); r = s.math("SUBTRACT", r, s.math("MULTIPLY", k, .15))
    s.l(c, s.b.inputs["Base Color"]); s.l(r, s.b.inputs["Roughness"])
    nm = s.n("ShaderNodeNormalMap"); nm.inputs[0].default_value = .6; nm.space = "OBJECT" if False else "TANGENT"
    bp = s.n("ShaderNodeBump"); bp.inputs["Strength"].default_value = .5; bp.inputs["Distance"].default_value = .003; s.l(s.math("ADD", n1, s.math("MULTIPLY", s.noise(P, 160, 3), .5)), bp.inputs["Height"]); s.l(bp.outputs[0], s.b.inputs["Normal"])
    return s.m
def metal(name, col, rough):
    s = N(name); s.b.inputs["Base Color"].default_value = (*col, 1); s.b.inputs["Metallic"].default_value = 1; s.b.inputs["Roughness"].default_value = rough; return s.m
boot_img = next(n.image for n in part["boots"].material_slots[0].material.node_tree.nodes if n.type == "TEX_IMAGE")
setmat(part["boots"], leather("Bento_couro_bota", (.42, .33, .27), .42, mud=.34, tex=boot_img))
M_belt = leather("Bento_couro_cinto", (.55, .42, .34), .40); M_brass = metal("Bento_latao", (.55, .38, .16), .34)
pm = part["cargo"].material_slots[0].material; pt = pm.node_tree; pb = next(n for n in pt.nodes if n.type == "BSDF_PRINCIPLED"); pb.inputs["Roughness"].default_value = .78
for n in pt.nodes:
    if n.type == "TEX_IMAGE": shrink(n.image, 1024)

# ---------------------------------------------------------------- calca dentro da bota
b = bmesh.new(); b.from_mesh(part["cargo"].data)
bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, .375), plane_no=(0, 0, -1), clear_outer=True)
b.normal_update()
for v in b.verts:
    v.co += v.normal * (.004 if v.co.z > .55 else -.004)
b.to_mesh(part["cargo"].data); b.free()

# ---------------------------------------------------------------- so aparece cabeca, pescoco e maos
for m in list(body.modifiers):
    if m.type == "MASK": body.modifiers.remove(m)
vis = body.vertex_groups.new(name="visivel"); gi = {g.index: g.name for g in body.vertex_groups}; bodyg = body.vertex_groups["body"].index
keepb = {n for n in bones if n.startswith(("head", "neck", "hand", "index", "middle", "ring", "pinky", "thumb"))}
wrist = [rig.data.bones[n].head_local for n in ("hand_l", "hand_r")]
ids = []
for v in body.data.vertices:
    gs = {gi[g.group]: g.weight for g in v.groups}
    if gs.get("body", 0) < .5: continue
    if sum(w for n, w in gs.items() if n in keepb) > .22 or min((v.co - w).length for w in wrist) < .07: ids.append(v.index)
vis.add(ids, 1, "REPLACE"); mk = body.modifiers.new("So_visivel", "MASK"); mk.vertex_group = "visivel"; print("## corpo visivel", len(ids))
sk = body.material_slots[0].material; sb = next(n for n in sk.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
sb.inputs["Roughness"].default_value = .46; sb.inputs["Subsurface Weight"].default_value = .12; sb.inputs["Subsurface Radius"].default_value = (1, .3, .15); sb.inputs["Subsurface Scale"].default_value = .006; sb.inputs["Specular IOR Level"].default_value = .55
nz = sk.node_tree.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 420; nz.inputs["Detail"].default_value = 3
tc = sk.node_tree.nodes.new("ShaderNodeTexCoord"); sk.node_tree.links.new(tc.outputs["Generated"], nz.inputs["Vector"])
sbp = sk.node_tree.nodes.new("ShaderNodeBump"); sbp.inputs["Strength"].default_value = .18; sbp.inputs["Distance"].default_value = .0012; sk.node_tree.links.new(nz.outputs[0], sbp.inputs["Height"]); sk.node_tree.links.new(sbp.outputs[0], sb.inputs["Normal"])

# ---------------------------------------------------------------- pesos por proximidade do casaco
src = coat; cw = [{src.vertex_groups[g.group].name: g.weight for g in v.groups if src.vertex_groups[g.group].name in bones} for v in src.data.vertices]
kd = kdtree.KDTree(len(cw)); [kd.insert(v.co, v.index) for v in src.data.vertices]; kd.balance()
def skin_like(o, rigid=None):
    for n in bones: o.vertex_groups.new(name=n)
    if rigid:
        o.vertex_groups[rigid].add(range(len(o.data.vertices)), 1, "REPLACE")
    else:
        for v in o.data.vertices:
            acc = {}
            for _, i, d in kd.find_n(v.co, 5):
                for n, w in cw[i].items(): acc[n] = acc.get(n, 0) + w / (d + .003) ** 2
            t = sum(acc.values()); [o.vertex_groups[n].add([v.index], w / t, "REPLACE") for n, w in acc.items() if w / t > .01]
    m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig; o.parent = rig
def obj(name, bm, *mats, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); body.users_collection[0].objects.link(o); setmat(o, *mats); rest_attr(o)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return o
def box(bm, c, s, R=Matrix(), bev=.004, seg=3, mat=0):
    r = bmesh.ops.create_cube(bm, size=1); vs = r["verts"]
    for v in vs: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    es = list({e for v in vs for e in v.link_edges})
    g = bmesh.ops.bevel(bm, geom=es, offset=bev, segments=seg, affect="EDGES", profile=.5)
    allv = {v for f in g["faces"] for v in f.verts} | {v for v in vs if v.is_valid}
    stack = list(allv); seen = set(allv)
    while stack:
        v = stack.pop()
        for e in v.link_edges:
            w = e.other_vert(v)
            if w not in seen: seen.add(w); stack.append(w)
    for v in seen: v.co = R @ v.co + Vector(c)
    for f in {f for v in seen for f in v.link_faces}: f.material_index = mat
    return seen

# ---------------------------------------------------------------- cinto, fivela, bolsa
cb = bmesh.new(); cb.from_mesh(coat.data); bvh = BVHTree.FromBMesh(cb); cb.free()
ZB, NB = 1.075, 96; cy = -.03
def rad(t, z):
    d = Vector((math.cos(t), math.sin(t), 0)); best = None; o0 = Vector((0, cy, z)); k = .0
    h = bvh.ray_cast(o0 + d * .34, -d); return .34 - h[3] if h[0] else .17
prof = {dz: np.array([rad(2 * math.pi * j / NB, ZB + dz) for j in range(NB)]) for dz in (-.022, 0, .022)}
for k in prof:
    r = prof[k]
    for _ in range(6): r = np.maximum(r, (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4)
    for _ in range(3): r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4 + .0004
    prof[k] = r
R = np.maximum(np.maximum(prof[-.022], prof[0]), prof[.022] * .985)
bm = bmesh.new(); rows = []
for off, dz in ((.001, -.021), (.0065, -.0205), (.0072, -.018), (.0072, .018), (.0065, .0205), (.001, .021)):
    rows.append([bm.verts.new((math.cos(2 * math.pi * j / NB) * (R[j] + off), cy + math.sin(2 * math.pi * j / NB) * (R[j] + off), ZB + dz)) for j in range(NB)])
for a, c in zip(rows, rows[1:]):
    for j in range(NB): bm.faces.new((a[j], a[(j + 1) % NB], c[(j + 1) % NB], c[j]))
belt = obj("Bento_cinto", bm, M_belt); skin_like(belt)
jf = int(NB * .75); fy = cy - (R[jf] + .0085)
bm = bmesh.new()
for c, s in (((0, fy, ZB + .027), (.062, .0065, .008)), ((0, fy, ZB - .027), (.062, .0065, .008)), ((-.029, fy, ZB), (.008, .0065, .060)), ((.029, fy, ZB), (.008, .0065, .060)), ((.004, fy - .003, ZB), (.050, .004, .005))): box(bm, c, s, bev=.002, seg=2)
buckle = obj("Bento_fivela", bm, M_brass); skin_like(buckle, "pelvis")
t = math.radians(205); jp = int(NB * 205 / 360); d = Vector((math.cos(t), math.sin(t), 0)); Rz = Matrix.Rotation(t + math.pi / 2, 4, "Z"); c0 = Vector((0, cy, ZB - .052)) + d * (R[jp] + .034)
bm = bmesh.new(); box(bm, c0, (.125, .050, .115), Rz, .014, 4); box(bm, c0 + d * .0045 + Vector((0, 0, .030)), (.131, .054, .062), Rz, .012, 4); box(bm, c0 + d * .034 + Vector((0, 0, .008)), (.022, .008, .030), Rz, .003, 2); n0 = len(bm.faces); box(bm, c0 + d * .037 + Vector((0, 0, .004)), (.014, .008, .014), Rz, .003, 2, 1)
pouch = obj("Bento_bolsa", bm, M_belt, M_brass); skin_like(pouch, "pelvis")

# ---------------------------------------------------------------- botoes e broche
def disc(bm, c, no, r, h):
    q = Vector(no).to_track_quat("Z", "Y").to_matrix().to_4x4(); prof = ((0, h), (r * .55, h), (r * .72, h * .80), (r * .86, h * 1.25), (r, h * .8), (r, 0))
    S = 20; rr = [[bm.verts.new(Vector(c) + (q @ Vector((math.cos(2 * math.pi * j / S) * a, math.sin(2 * math.pi * j / S) * a, z)))) for j in range(S)] for a, z in prof[1:]]
    bm.faces.new(rr[0]); [bm.faces.new((p[j], p[(j + 1) % S], q2[(j + 1) % S], q2[j])[::-1]) for p, q2 in zip(rr, rr[1:]) for j in range(S)]
bm = bmesh.new()
for z in (1.300, 1.225, 1.150, 1.000, .930):
    h = bvh.ray_cast(Vector((.0, -.5, z)), Vector((0, 1, 0)))
    if h[0]: disc(bm, h[0], h[1] if h[1].y < 0 else -h[1], .0125, .0055)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); buttons = obj("Bento_botoes", bm, M_brass); skin_like(buttons)

# ---------------------------------------------------------------- barba de fios
bb = part["beard"]; bbm = bmesh.new(); bbm.from_mesh(bb.data); bmesh.ops.triangulate(bbm, faces=bbm.faces); bbm.normal_update()
hbm = bmesh.new(); hbm.from_mesh(body.data)
kbs = body.data.shape_keys.key_blocks; mixco = np.array([v.co[:] for v in body.data.vertices]); base0 = np.array([p.co[:] for p in kbs[0].data])
mixco = base0.copy()
for kb in kbs[1:]:
    if kb.value: mixco += (np.array([p.co[:] for p in kb.data]) - np.array([p.co[:] for p in kb.relative_key.data])) * kb.value
for v, c in zip(hbm.verts, mixco): v.co = c
fbvh = BVHTree.FromBMesh(hbm)
bbvh = BVHTree.FromBMesh(bbm)
hbm.normal_update(); hbm.verts.ensure_lookup_table()
mask = np.zeros(len(hbm.verts))
for v in hbm.verts:
    if v.index < 13380 and v.co.z > 1.55:
        h = bbvh.ray_cast(v.co - v.normal * .004, v.normal, .05); q = bbvh.find_nearest(v.co, .03)
        if h[0] is not None: mask[v.index] = 1
        elif q[0] is not None and q[3] < .006: mask[v.index] = .8
for _ in range(2):
    nm_ = mask.copy()
    for v in hbm.verts:
        if v.co.z > 1.55 and v.link_edges: nm_[v.index] = .5 * mask[v.index] + .5 * sum(mask[e.other_vert(v).index] for e in v.link_edges) / len(v.link_edges)
    mask = nm_
at_ = body.data.attributes.new("barba", "FLOAT", "POINT"); at_.data.foreach_set("value", mask.astype(np.float32))
lipg = body.vertex_groups["lips"].index; lipset = {v.index for v in body.data.vertices if any(g.group == lipg and g.weight > .5 for g in v.groups)}
bmesh.ops.triangulate(hbm, faces=[f for f in hbm.faces if any(mask[v.index] > .3 for v in f.verts)])
tris = [f for f in hbm.faces if len(f.verts) == 3 and all(mask[v.index] > .30 for v in f.verts) and not any(v.index in lipset for v in f.verts) and f.normal.y < .55]
ar = np.array([f.calc_area() * np.mean([mask[v.index] for v in f.verts]) for f in tris]); NS = 15000; V, F, tone = [], [], []
for i in rng.choice(len(tris), NS, p=ar / ar.sum()):
    f = tris[i]; r1, r2 = rng.random(2); s1 = math.sqrt(r1); a, bq, c = (v.co for v in f.verts); p = a * (1 - s1) + bq * (s1 * (1 - r2)) + c * (s1 * r2)
    nn = (f.verts[0].normal * (1 - s1) + f.verts[1].normal * (s1 * (1 - r2)) + f.verts[2].normal * (s1 * r2)).normalized()
    h = bbvh.ray_cast(p - nn * .004, nn, .06); th = max(0, (h[3] - .004)) if h[0] is not None else .001
    L = min(.030, .0055 + th * 1.10) * (.70 + .55 * rng.random()); upper = p.z > 1.685 and abs(p.x) < .035
    fall = Vector((p.x * 9, -.15, -.55)) if upper else Vector((0, -.12, -.80))
    dr = (nn * .62 + fall + Vector(rng.normal(0, .17, 3))).normalized(); side = dr.cross(Vector(rng.normal(0, 1, 3))).normalized(); wd = .00036 + rng.random() * .00020
    pts = []; pos = p - nn * .0008; dd = dr.copy()
    for k in range(5):
        pts.append(pos.copy()); dd = (dd + Vector((0, .02, -.16)) + Vector(rng.normal(0, .05, 3))).normalized(); pos = pos + dd * (L / 4)
    st = len(V); g = rng.random()
    for k, pp in enumerate(pts):
        w = wd * (1 - .80 * k / 4); V += [pp - side * w, pp + side * w]; tone += [g, g]
    F += [(st + 2 * k, st + 2 * k + 1, st + 2 * k + 3, st + 2 * k + 2) for k in range(4)]
me = bpy.data.meshes.new("Bento_barba"); me.from_pydata(V, [], F); hair = bpy.data.objects.new("Bento_barba", me); body.users_collection[0].objects.link(hair)
at = me.attributes.new("tom", "FLOAT", "POINT"); at.data.foreach_set("value", tone); me.polygons.foreach_set("use_smooth", [True] * len(F))
s = N("Bento_pelo"); a = s.n("ShaderNodeAttribute", attribute_name="tom"); s.l(s.ramp(a.outputs["Fac"], [(0, (.010, .0055, .0032)), (.62, (.030, .016, .009)), (.90, (.055, .031, .018)), (1.0, (.20, .17, .15))]), s.b.inputs["Base Color"])
s.b.inputs["Roughness"].default_value = .42; s.b.inputs["Specular IOR Level"].default_value = .35; setmat(hair, s.m)
hd = {n: hair.vertex_groups.new(name=n) for n in bones}; hd["head"].add(range(len(V)), 1, "REPLACE"); m = hair.modifiers.new("Armature", "ARMATURE"); m.object = rig; hair.parent = rig
bpy.data.objects.remove(bb, do_unlink=True)
st_ = sk.node_tree; src_c = sb.inputs["Base Color"].links[0].from_socket
def skmix(f, a, col, mode):
    x = st_.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode; st_.links.new(a, x.inputs[6]); x.inputs[7].default_value = (*col, 1)
    if hasattr(f, "links"): st_.links.new(f, x.inputs[0])
    else: x.inputs[0].default_value = f
    return x.outputs[2]
ba = st_.nodes.new("ShaderNodeAttribute"); ba.attribute_name = "barba"; mu = st_.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = .80; st_.links.new(ba.outputs["Fac"], mu.inputs[0])
c1 = skmix(1.0, src_c, (.86, .72, .62), "MULTIPLY"); st_.links.new(skmix(mu.outputs[0], c1, (.030, .018, .012), "MIX"), sb.inputs["Base Color"])
print("## fios de barba", len(F) // 4)

# ---------------------------------------------------------------- expressoes seguem nos acessorios do rosto
kn = [k for k in kbs if k.name.startswith("FX_")]; vis_ids = [i for i in range(len(mixco)) if mixco[i][2] > 1.55 and i < 13380]
fkd = kdtree.KDTree(len(vis_ids)); [fkd.insert(mixco[i], i) for i in vis_ids]; fkd.balance()
delta = {k.name: np.array([p.co[:] for p in k.data]) - np.array([p.co[:] for p in k.relative_key.data]) for k in kn}
for o in (part["eyebrow"], part["eyelashes"], hair, part["teeth"], part["tongue"]):
    if not o.data.shape_keys: o.shape_key_add(name="Basis", from_mix=False)
    cs = np.array([v.co[:] for v in o.data.vertices]); nn = [fkd.find_n(c, 4) for c in cs]
    ii = np.array([[x[1] for x in r] for r in nn]); ww = 1 / (np.array([[x[2] for x in r] for r in nn]) + .001) ** 2; ww /= ww.sum(1, keepdims=True)
    for k in kn:
        dd = (delta[k.name][ii] * ww[..., None]).sum(1)
        if o is part["teeth"]:                          # so a arcada de baixo desce com o queixo
            low = cs[:, 2] < np.median(cs[:, 2]); dd = np.zeros_like(dd) + ((np.array([0, .004, -.016]) * low[:, None]) if k.name == "FX_jawOpen" else 0)
        if np.abs(dd).max() < 1e-5: continue
        kb = o.shape_key_add(name=k.name, from_mix=False); kb.data.foreach_set("co", (cs + dd).ravel())
        fc = kb.driver_add("value"); dv = fc.driver; dv.type = "SUM"; v = dv.variables.new(); v.type = "SINGLE_PROP"; v.targets[0].id_type = "KEY"; v.targets[0].id = body.data.shape_keys; v.targets[0].data_path = f'key_blocks["{k.name}"].value'

# ---------------------------------------------------------------- espessura e suavidade dos tecidos
for o, th in ((coat, .0035), (cape, .0035)):
    m = o.modifiers.new("Armature", "ARMATURE"); m.object = rig; o.parent = rig
    m = o.modifiers.new("Espessura", "SOLIDIFY"); m.thickness = th; m.offset = 0
    m = o.modifiers.new("Suave", "SUBSURF"); m.levels = 1; m.render_levels = 1

# ---------------------------------------------------------------- lampiao
lp = os.path.join(AS, "modelos", "Lantern_01"); lf = next(f for f in os.listdir(lp) if f.endswith(".blend"))
with bpy.data.libraries.load(os.path.join(lp, lf), link=False) as (src_, dst): dst.objects = list(src_.objects)
lan = [o for o in dst.objects if o and o.type == "MESH"]
for o in lan:
    body.users_collection[0].objects.link(o); print("## lampiao", o.name, [round(x, 3) for x in o.dimensions], "z", round(min(v.co.z for v in o.data.vertices), 3), round(max(v.co.z for v in o.data.vertices), 3), [m.name for m in o.data.materials])
for im in bpy.data.images:
    if im.size[0] > 2048: shrink(im, 2048)
c = bpy.data.collections.new("Bento"); sc.collection.children.link(c)
for o in list(bpy.data.objects):
    if o.type in ("MESH", "ARMATURE", "EMPTY"):
        for q in list(o.users_collection): q.objects.unlink(o)
        c.objects.link(o)
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=A[1], compress=False); print("## salvo", round(os.path.getsize(A[1]) / 1e6), "MB")
