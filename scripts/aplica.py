"""Poe as animacoes gravadas (npz) no esqueleto e no lampiao, cada plano na sua faixa de quadros."""
import bpy, numpy as np, os
from comum import *
from mathutils import Matrix, Vector
def acao(idb, nome):
    act = bpy.data.actions.new(nome); slot = act.slots.new(id_type=idb.id_type, name=idb.name); st = act.layers.new("Base").strips.new(type="KEYFRAME"); idb.animation_data_create(); idb.animation_data.action = act; idb.animation_data.action_slot = slot; return st.channelbag(slot, ensure=True)
def chaves(cb, path, idx, fr, val, inter=1):
    fc = cb.fcurves.find(path, index=idx) if idx is not None else cb.fcurves.find(path); fc = fc or (cb.fcurves.new(path, index=idx) if idx is not None else cb.fcurves.new(path)); k0 = len(fc.keyframe_points); n = len(fr); co0 = np.zeros(k0 * 2, np.float32); fc.keyframe_points.foreach_get("co", co0); fc.keyframe_points.add(n); co = np.r_[co0, np.stack([np.asarray(fr, float), np.broadcast_to(np.asarray(val, float), len(fr))], -1).astype(np.float32).ravel()]; fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", np.full(k0 + n, inter, np.int32)); fc.update(); return fc
def dados(s): return np.load(f"{RAIZ}/assets/personagem/anim/{s}.npz")
def corpo(rig, inicios):
    """inicios = {plano: quadro em que o quadro 0 do plano cai}"""
    Z = {s: dados(s) for s in inicios}; BN = [str(b) for b in next(iter(Z.values()))["ossos"]]; cb = acao(rig, "Bento_corrida"); fr = np.concatenate([Z[s]["quadros"] + f0 for s, f0 in inicios.items()]); q = np.concatenate([Z[s]["q"] for s in inicios]); lp = np.concatenate([Z[s]["pelvis"] for s in inicios])
    for i, b in enumerate(BN):
        rig.pose.bones[b].rotation_mode = "QUATERNION"
        if b == "Root": continue
        for k in range(4): chaves(cb, f'pose.bones["{b}"].rotation_quaternion', k, fr, q[:, i, k])
    for k in range(3): chaves(cb, 'pose.bones["pelvis"].location', k, fr, lp[:, k])
    return Z
def lampiao(piv, Z, inicios):
    from movimento import qm
    piv.rotation_mode = "QUATERNION"; cb = acao(piv, "Lampiao"); fr = np.concatenate([Z[s]["quadros"] + f0 for s, f0 in inicios.items()]); lo = np.concatenate([Z[s]["mao"] for s in inicios]); q = qm(np.concatenate([Z[s]["lamp_R"] for s in inicios]))
    for k in range(1, len(q)):
        if q[k] @ q[k - 1] < 0: q[k] *= -1
    for k in range(3): chaves(cb, "location", k, fr, lo[:, k])
    for k in range(4): chaves(cb, "rotation_quaternion", k, fr, q[:, k])
def pega_lampiao(col, ALCA=.283):
    """vazio no punho + modelo pendurado"""
    piv = bpy.data.objects.new("Lampiao_punho", None); piv.empty_display_size = .05; col.objects.link(piv)
    for n in ("Lantern_01", "Lantern_01_glass"): o = bpy.data.objects[n]; o.parent = piv; o.matrix_parent_inverse = Matrix(); o.location = (0, 0, -ALCA); o.rotation_euler = (0, 0, 0)
    return piv
