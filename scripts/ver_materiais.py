import bpy, sys
for p in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.open_mainfile(filepath=p, load_ui=False, use_scripts=False)
    for m in bpy.data.materials:
        if not m.use_nodes or m.users == 0 or "sphere" in m.name: continue
        out = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
        print("##", m.name, m.surface_render_method, "back", m.use_backface_culling, "disp", bool(out and out.inputs[1].links), "| nos:", " ".join(sorted({n.type for n in m.node_tree.nodes})))
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image: print("##     ", n.image.name, n.image.size[0], "->", [l.to_node.type + "." + l.to_socket.name for o in n.outputs for l in o.links])
