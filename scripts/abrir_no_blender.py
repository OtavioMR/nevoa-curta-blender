"""Deixa a cena pronta para o usuario ver: abre no plano da cabana, vista da camera, sem enfeites. Rodar dentro do Blender aberto."""
import bpy
from mathutils import Euler
sc = bpy.context.scene; sc.frame_set(7181); sc.camera = bpy.data.objects["CAM_S7"]; sc.use_preview_range = True; sc.frame_preview_start, sc.frame_preview_end = 7001, 7192
bpy.ops.object.select_all(action="DESELECT") if bpy.context.mode == "OBJECT" else None
n = 0
for w in bpy.context.window_manager.windows:
    for a in w.screen.areas:
        if a.type != "VIEW_3D": continue
        sp = a.spaces.active; sp.region_3d.view_perspective = "CAMERA"; sp.overlay.show_overlays = False; sp.show_gizmo = False; sp.shading.type = "SOLID"; sp.shading.light = "STUDIO"; sp.shading.color_type = "MATERIAL"; sp.lock_camera = False; n += 1
result = {"areas_3d": n, "quadro": sc.frame_current, "camera": sc.camera.name, "objetos": len(sc.objects), "arquivo": bpy.data.filepath}
