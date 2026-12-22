"""Junta os modelos CC0 em bibliotecas leves. uso: -- saida.blend pasta_modelos id:filtro:maxfaces[:prefixo] ..."""
import bpy, sys, os, re
A = sys.argv[sys.argv.index("--") + 1:]; out, M = A[0], A[1]
bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
sc = bpy.context.scene
for spec in A[2:]:
    aid, filt, mx, pre = (spec.split(":") + [""])[:4]; mx = int(mx)
    d = os.path.join(M, aid); f = next(x for x in os.listdir(d) if x.endswith(".blend"))
    with bpy.data.libraries.load(os.path.join(d, f), link=False) as (a, b):
        b.objects = [o for o in a.objects if re.search(filt, o)]
    c = bpy.data.collections.new(pre or aid); sc.collection.children.link(c); n = 0
    for o in b.objects:
        if o is None: continue
        if o.type != "MESH": bpy.data.objects.remove(o); continue
        c.objects.link(o); o.parent = None; o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0)
        for m in list(o.modifiers): o.modifiers.remove(m)
        fc = len(o.data.polygons)
        if fc > mx:
            bpy.context.view_layer.objects.active = o
            m = o.modifiers.new("d", "DECIMATE"); m.ratio = mx / fc
            dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old)
        n += 1; zs = [v.co.z for v in o.data.vertices]
        print("## %-36s %7d -> %6d  dim %s zmin %.2f" % (o.name, fc, len(o.data.polygons), tuple(round(x, 2) for x in o.dimensions), min(zs)))
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=True); print("## salvo", os.path.basename(out), round(os.path.getsize(out) / 1e6), "MB")
