# 用法: blender -b <proto.blend> --python render_final.py -- <输出前缀>
# 成品渲染：160 采样、全分辨率，6 个机位（含 R08 式正面特写）。
import bpy, sys
def use_gpu(sc):
    """优先 OptiX，其次 CUDA / HIP / Metal，都没有就用 CPU。"""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices(); devs = [d for d in prefs.devices if d.type == kind]
        if devs:
            for d in prefs.devices: d.use = d.type == kind
            sc.cycles.device = "GPU"; print("Cycles device:", kind); return
    sc.cycles.device = "CPU"; print("Cycles device: CPU")
pre = sys.argv[sys.argv.index("--") + 1]; sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 160; sc.cycles.use_denoising = True
use_gpu(sc); sc.view_settings.view_transform = "AgX"; sc.render.film_transparent = True; sc.render.resolution_percentage = 100
for key, n, res in (("face", "VIEW face close (R08-like)", (1920, 1080)), ("front", "VIEW front (R01-like)", (1920, 1080)), ("side", "VIEW side (R03-like)", (1920, 1080)), ("top", "REF R05 top ortho", (1920, 1080)),
                    ("q34", "VIEW three-quarter (R15-like)", (1920, 1080)), ("cam01", "CAM 01 | Front three quarter (orig cam)", (1200, 920))):
    sc.camera = bpy.data.objects[n]; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = f"{pre}_{key}.png"; bpy.ops.render.render(write_still=True)
print("FINAL DONE")
