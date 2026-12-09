# 用法: blender -b <proto.blend> --python render_proto.py -- <输出前缀> <sil|beauty|all> [采样]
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
a = sys.argv[sys.argv.index("--") + 1:]; pre, mode = a[0], a[1]; spp = int(a[2]) if len(a) > 2 else 96
sc = bpy.context.scene
def setcam(n): sc.camera = bpy.data.objects[n]
if mode in ("sil", "all"):
    sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading
    sh.light = "FLAT"; sh.color_type = "SINGLE"; sh.single_color = (1, 1, 1); sh.show_shadows = False; sh.show_cavity = False
    sc.world.color = (0, 0, 0); sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
    for key, n in (("sil05", "REF R05 top ortho"), ("sil23", "REF R23 side ortho")):
        setcam(n); sc.render.filepath = f"{pre}_{key}.png"; bpy.ops.render.render(write_still=True)
if mode in ("beauty", "all"):
    sc.render.engine = "CYCLES"; sc.cycles.samples = spp; sc.cycles.use_denoising = True
    use_gpu(sc); sc.view_settings.view_transform = "AgX"; sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 50
    for key, n in (("front", "VIEW front (R01-like)"), ("side", "VIEW side (R03-like)"), ("top", "REF R05 top ortho"), ("q34", "VIEW three-quarter (R15-like)"), ("cam01", "CAM 01 | Front three quarter (orig cam)")):
        setcam(n); sc.render.filepath = f"{pre}_{key}.png"; bpy.ops.render.render(write_still=True)
print("RENDER DONE")
