# -*- coding: utf-8 -*-
"""给任意 T100 模型渲染两张对齐参考图的剪影，并统计对象数、顶点数和包围盒。
用法: blender -b <模型.blend> --python silhouette.py -- <输出前缀>
输出: <前缀>_sil05.png、<前缀>_sil23.png（白色剪影、黑底，1920×1080）和 <前缀>_stats.json。

模型需要遵守 08 篇第 1 步的坐标约定：米制、Z 向上、机头朝 −Y、机身中心在原点（R05 像素 1003,526）、地面 Z=0。
地面、灯光、相机、参考图平面等非模型对象请放进名字以 STUDIO 开头的集合，或设为不参与渲染（hide_render）；
它们不计入剪影和统计。两台参考相机若已存在（proto_build.py 生成的模型）就直接用，否则按同一参数新建。"""
import bpy, sys, json, math, os
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
pre = os.path.abspath(a[0] if a else "out/model")
sc = bpy.context.scene
K05, K23 = 0.002477, 0.001071          # mm/px 换算成 m/px，见 params.py
CAMS = {
    "REF R05 top ortho": (((960 - 1003) * K05, (526 - 540) * K05, 6), (0, 0, 0), 1920 * K05),
    "REF R23 side ortho": ((6, (960 - 1062) * K23, (940 - 540) * K23), (math.radians(90), 0, math.radians(90)), 1920 * K23),
}


def in_studio(o):
    return any(c.name.startswith("STUDIO") for c in o.users_collection)


# 非模型对象：STUDIO 集合里的、隐藏渲染的、相机和灯光
model = [o for o in sc.objects if not in_studio(o) and not o.hide_render and o.type not in ("CAMERA", "LIGHT", "LIGHT_PROBE", "EMPTY", "SPEAKER")]
hidden = []
for o in sc.objects:
    if o not in model and o.type not in ("CAMERA",) and not o.hide_render:
        o.hide_render = True; hidden.append(o.name)

for name, (loc, rot, ortho) in CAMS.items():
    if name not in bpy.data.objects:
        cd = bpy.data.cameras.new(name); cd.type = "ORTHO"; cd.ortho_scale = ortho; cd.clip_end = 100
        o = bpy.data.objects.new(name, cd); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot

sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading
sh.light = "FLAT"; sh.color_type = "SINGLE"; sh.single_color = (1, 1, 1); sh.show_shadows = False; sh.show_cavity = False
if sc.world is None: sc.world = bpy.data.worlds.new("World")
sc.world.color = (0, 0, 0); sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
sc.render.image_settings.file_format = "PNG"
for key, n in (("sil05", "REF R05 top ortho"), ("sil23", "REF R23 side ortho")):
    sc.camera = bpy.data.objects[n]; sc.render.filepath = f"{pre}_{key}.png"
    bpy.ops.render.render(write_still=True)

# 统计：评估后的网格（含修改器）
dg = bpy.context.evaluated_depsgraph_get(); nv = 0; lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
for o in model:
    if o.type not in ("MESH", "CURVE", "SURFACE", "META", "FONT"): continue
    e = o.evaluated_get(dg)
    try:
        m = e.to_mesh()
    except RuntimeError:
        continue
    if m is None: continue
    n = len(m.vertices); nv += n
    if n:
        co = np.empty(n * 3); m.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        mw = np.array(e.matrix_world); w = co @ mw[:3, :3].T + mw[:3, 3]
        lo = Vector(np.minimum(np.array(lo), w.min(0))); hi = Vector(np.maximum(np.array(hi), w.max(0)))
    e.to_mesh_clear()
st = {"objects": len(model), "vertices_evaluated": nv,
      "bbox_min": [round(x, 4) for x in lo], "bbox_max": [round(x, 4) for x in hi],
      "size_xyz_m": [round(h - l, 4) for h, l in zip(hi, lo)],
      "excluded_non_model": len(hidden),
      "text_objects": len([o for o in bpy.data.objects if o.type == "FONT"]), "blender": bpy.app.version_string}
json.dump(st, open(f"{pre}_stats.json", "w"), indent=1)
print("SILHOUETTE DONE", json.dumps(st))
