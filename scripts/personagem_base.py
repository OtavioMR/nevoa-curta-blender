"""Gera a base do personagem (MPFB, recursos CC0). Roda no perfil isolado do Blender."""
import bpy, sys, os, glob
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.services.locationservice import LocationService
D = LocationService.get_user_data()

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

macro = TargetService.get_default_macro_info_dict()
macro.update(gender=1.0, age=0.62, muscle=0.66, weight=0.54, proportions=0.70, height=0.60)
macro["race"] = {"asian": 0.12, "caucasian": 0.58, "african": 0.30}
body = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=True, scale=0.1, macro_detail_dict=macro)
body.name = "Bento_corpo"

# tracos proprios do rosto
TD = LocationService.get_mpfb_data("targets")
for rel, w in {
    "nose/nose-hump-incr": .40, "nose/nose-scale-vert-incr": .18, "nose/nose-point-down": .22, "nose/nose-width2-incr": .30, "nose/nose-nostrils-width-incr": .20,
    "head/head-rectangular": .45, "head/head-age-incr": .22, "chin/chin-width-incr": .40, "chin/chin-prominent-incr": .22, "chin/chin-bones-incr": .30,
    "cheek/l-cheek-bones-incr": .55, "cheek/r-cheek-bones-incr": .55, "cheek/l-cheek-volume-decr": .45, "cheek/r-cheek-volume-decr": .45,
    "eyes/l-eye-bag-incr": .50, "eyes/r-eye-bag-incr": .50, "eyebrows/eyebrows-trans-down": .25, "neck/neck-scale-horiz-incr": .30}.items():
    f = os.path.join(TD, *(rel + ".target.gz").split("/"))
    if os.path.exists(f): TargetService.load_target(body, f, weight=w, name=os.path.basename(rel))
    else: print("!! sem alvo", rel)

def find(sub, pat):
    r = glob.glob(os.path.join(D, sub, "**", pat), recursive=True)
    if not r: print("!! nao achei", sub, pat)
    return r[0] if r else None

rig = HumanService.add_builtin_rig(body, "game_engine")
rig.name = "Bento_rig"
skin = find("skins/middleage_caucasian_male", "*.mhmat")
HumanService.set_character_skin(skin, body, skin_type="MAKESKIN", material_instances=False)

def wear(sub, pat, kind, sd=0):
    f = find(sub, pat)
    if not f: return None
    try:
        o = HumanService.add_mhclo_asset(f, body, asset_type=kind, subdiv_levels=sd, material_type="MAKESKIN")
        print("## vestiu", os.path.basename(f), o.name, len(o.data.vertices))
        return o
    except Exception as e:
        print("!! falhou", f, repr(e))

wear("eyes/high-poly", "*.mhclo", "Eyes")
wear("eyebrows/eyebrow012", "*.mhclo", "Eyebrows")
wear("eyelashes/eyelashes02", "*.mhclo", "Eyelashes")
wear("teeth/teeth_base", "*.mhclo", "Teeth")
wear("tongue/tongue01", "*.mhclo", "Tongue")
wear("clothes/cortu_cargo_pants", "*.mhclo", "Clothes", 1)
wear("clothes/culturalibre_male_boots", "*.mhclo", "Clothes", 0)
wear("clothes/donitz_monk_robe_hood", "donitz_monk_robe_hood.mhclo", "Clothes", 1)
wear("clothes/grinsegold_beard_sigmund_wip", "*.mhclo", "Clothes", 1)

# expressoes (peso 0, animadas depois)
FU = ["browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight", "eyeBlinkLeft", "eyeBlinkRight", "eyeSquintLeft", "eyeSquintRight",
      "eyeWideLeft", "eyeWideRight", "jawOpen", "mouthStretchLeft", "mouthStretchRight", "mouthUpperUpLeft", "mouthUpperUpRight", "mouthLowerDownLeft", "mouthLowerDownRight",
      "mouthFrownLeft", "mouthFrownRight", "noseSneerLeft", "noseSneerRight", "cheekSquintLeft", "cheekSquintRight"]
for n in FU: TargetService.load_target(body, os.path.join(D, "targets", "faceunits", n + ".target"), weight=0.0, name="FX_" + n)
for k in body.data.shape_keys.key_blocks:
    if k.name.startswith("FX_"): k.slider_max = 1.0; k.value = 0.0
print("## expressoes", sum(k.name.startswith("FX_") for k in body.data.shape_keys.key_blocks))

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("## altura", round(max((body.matrix_world @ v.co).z for v in body.data.vertices), 3))
for o in bpy.data.objects:
    print("##", o.name, o.type, [m.name for m in o.modifiers], [s.material.name if s.material else None for s in o.material_slots][:3])
print("## ossos", [b.name for b in rig.data.bones])
