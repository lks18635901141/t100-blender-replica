# -*- coding: utf-8 -*-
"""T100 参考图原型机生成器（空白文件起步，只用 params.py 的参考图量取尺寸）。
用法: blender -b --factory-startup --python proto_build.py -- <输出.blend> <统计.json>"""
import bpy, bmesh, math, sys, json, os
import numpy as np
from mathutils import Vector, Matrix
WORK = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, WORK); sys.dont_write_bytecode = True   # 不在 prototype/ 里留 __pycache__
from params import P
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(WORK, "out", "T100_prototype.blend")
STATS = argv[1] if len(argv) > 1 else os.path.join(WORK, "out", "T100_prototype_stats.json")
rad = math.radians

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
sc = bpy.context.scene; sc.unit_settings.system = "METRIC"
ROOT = bpy.data.collections.new("T100 PROTO | from 26 refs"); sc.collection.children.link(ROOT)
def coll(name):
    c = bpy.data.collections.new(name); ROOT.children.link(c); return c

# ---------------- 材质 ----------------
M = {}
def mat(key, rgb, rough=0.5, metal=0.0, sss=0.0, coat=0.0, emit=None, estr=0.0, transm=0.0, alpha=1.0):
    m = bpy.data.materials.new(key); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (0.02, 0.02, 0.02)
    if coat: b.inputs["Coat Weight"].default_value = coat
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    if transm: b.inputs["Transmission Weight"].default_value = transm
    if alpha < 1: b.inputs["Alpha"].default_value = alpha
    m.diffuse_color = (*rgb, 1); M[key] = m; return m
mat("灰塑料", (0.58, 0.60, 0.62), 0.42)
mat("浅灰塑料", (0.72, 0.73, 0.74), 0.40)
mat("深灰塑料", (0.22, 0.23, 0.24), 0.45)
mat("黑塑料", (0.025, 0.026, 0.028), 0.38)
mat("HDPE白", (0.92, 0.93, 0.92), 0.45, sss=0.05)
mat("铝", (0.72, 0.72, 0.73), 0.42, 1.0)
mat("暗铝", (0.30, 0.30, 0.31), 0.35, 1.0)
mat("橙色", (0.95, 0.30, 0.04), 0.40)
mat("桨叶", (0.065, 0.068, 0.072), 0.48)
mat("橡胶", (0.02, 0.02, 0.02), 0.75)
mat("镜头紫", (0.18, 0.05, 0.30), 0.05, coat=1.0)
mat("镜头黑", (0.01, 0.01, 0.012), 0.05, coat=1.0)
mat("LED白", (1, 1, 1), 0.3, emit=(1, 0.97, 0.9), estr=6)
mat("LED绿", (0.1, 0.9, 0.2), 0.3, emit=(0.15, 1, 0.25), estr=4)
mat("软管", (0.92, 0.93, 0.95), 0.15, transm=0.6)
# 碳纤维：程序化斜纹
cf = bpy.data.materials.new("碳纤维"); cf.use_nodes = True; nt = cf.node_tree; b = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (260, 260, 260)
wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "DIAGONAL"; wv.inputs["Scale"].default_value = 1.0
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.012, 0.012, 0.014, 1); cr.color_ramp.elements[1].color = (0.06, 0.06, 0.065, 1)
nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
nt.links.new(wv.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
b.inputs["Roughness"].default_value = 0.42; b.inputs["Coat Weight"].default_value = 0.25; b.inputs["Coat Roughness"].default_value = 0.25; cf.diffuse_color = (0.03, 0.03, 0.035, 1); M["碳纤维"] = cf

# ---------------- 基础建模函数 ----------------
def smooth(me):
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
def mkobj(name, me, c, m, sm=False):
    if sm: smooth(me)
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    if m: me.materials.append(M[m] if isinstance(m, str) else m)
    return o
def bevel(o, w, segs=2, ang=35):
    if w <= 0: return o
    md = o.modifiers.new("Bevel", "BEVEL"); md.width = w; md.segments = segs; md.limit_method = "ANGLE"; md.angle_limit = rad(ang); md.harden_normals = True
    smooth(o.data); return o
MESH_CACHE = {}
def cached(key, fn):
    if key not in MESH_CACHE: MESH_CACHE[key] = fn()
    return MESH_CACHE[key]
def me_box(sx, sy, sz):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    me = bpy.data.meshes.new("box"); bm.to_mesh(me); bm.free(); return me
def box(name, c, m, size, loc, rot=(0, 0, 0), bev=0.004, segs=2, parent=None):
    o = mkobj(name, me_box(*size), c, m); o.location = loc; o.rotation_euler = rot; bevel(o, bev, segs)
    if parent: o.parent = parent
    return o
def me_cyl(r1, h, n=48, r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=r1, radius2=r1 if r2 is None else r2, depth=h)
    me = bpy.data.meshes.new("cyl"); bm.to_mesh(me); bm.free(); return me
def cyl(name, c, m, r, h, loc=(0, 0, 0), rot=(0, 0, 0), n=48, r2=None, bev=0.0, parent=None):
    o = mkobj(name, me_cyl(r, h, n, r2), c, m); o.location = loc; o.rotation_euler = rot
    if bev: bevel(o, bev, 2, 50)
    else: smooth(o.data)
    if parent: o.parent = parent
    return o
def cmesh(key, fn, mk):
    if key not in MESH_CACHE:
        m_ = fn(); m_.materials.append(M[mk]); MESH_CACHE[key] = m_
    return MESH_CACHE[key]
def align_z(p0, p1):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4(), d.length
def rod(name, c, m, p0, p1, r, n=32, r2=None, bev=0.0):
    mw, L = align_z(p0, p1); o = mkobj(name, me_cyl(r, L, n, r2), c, m); o.matrix_world = mw
    if bev: bevel(o, bev, 2, 50)
    else: smooth(o.data)
    return o
def me_lathe(prof, n=64):
    bm = bmesh.new(); vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b_ in zip(vs, vs[1:]): bm.edges.new((a, b_))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=n, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("lathe"); bm.to_mesh(me); bm.free(); smooth(me); return me
def lathe(name, c, m, prof, n=64, loc=(0, 0, 0), parent=None, me=None):
    o = mkobj(name, me or me_lathe(prof, n), c, m); o.location = loc
    if parent: o.parent = parent
    return o
def me_hull(pts):
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]
    res = bmesh.ops.convex_hull(bm, input=vs); bmesh.ops.delete(bm, geom=list({id(g): g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)}.values()), context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("hull"); bm.to_mesh(me); bm.free(); return me
def hull(name, c, m, pts, bev=0.004, loc=(0, 0, 0), parent=None):
    o = mkobj(name, me_hull(pts), c, m); o.location = loc; bevel(o, bev, 2, 20)
    if parent: o.parent = parent
    return o
def tube(name, c, m, pts, r, kind="BEZIER", res=10, parent=None):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_mode = "ROUND"; cu.bevel_depth = r; cu.bevel_resolution = 4
    cu.use_fill_caps = True; cu.resolution_u = res
    if kind == "BEZIER":
        sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
        for bp, q in zip(sp.bezier_points, pts): bp.co = q; bp.handle_left_type = bp.handle_right_type = "AUTO"
    else:
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for pp, q in zip(sp.points, pts): pp.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); c.objects.link(o); cu.materials.append(M[m])
    if parent: o.parent = parent
    return o
def sweep_rect(name, c, m, path, w, h, bev=0.003):
    """沿 XZ 平面路径扫一个矩形截面（提手、整流片）。"""
    bm = bmesh.new(); rings = []
    for i, p in enumerate(path):
        p = Vector(p); t = (Vector(path[min(i + 1, len(path) - 1)]) - Vector(path[max(i - 1, 0)])).normalized()
        nrm = Vector((-t.z, 0, t.x))
        rings.append([bm.verts.new(p + Vector((0, sy * w / 2, 0)) + nrm * sz * h / 2) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for a, b_ in zip(rings, rings[1:]):
        for k in range(4): bm.faces.new((a[k], a[(k + 1) % 4], b_[(k + 1) % 4], b_[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = mkobj(name, me, c, m); return bevel(o, bev, 2, 30)
def empty(name, c, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); c.objects.link(e); e.location = loc; e.rotation_euler = rot; e.empty_display_size = 0.08
    if parent: e.parent = parent
    return e

# ---------------- 01 中心机架 ----------------
C1 = coll("01 | Center frame & top deck")
fx, fy0, fy1, fz0, fz1 = P["frame_x"], -0.200, P["frame_y1"], P["frame_z0"], P["frame_z1"]
bx, by0, by1 = P["bay_x"], P["bay_y0"], P["bay_y1"]
zc, hz = (fz0 + fz1) / 2, fz1 - fz0
box("Frame beam front", C1, "灰塑料", (2 * fx - 0.06, by0 - fy0 + 0.01, hz), (0, (fy0 + by0) / 2, zc), bev=0.008)
box("Frame beam rear", C1, "灰塑料", (2 * fx - 0.06, fy1 - by1, hz), (0, (fy1 + by1) / 2, zc), bev=0.008)
for s in (-1, 1):
    box(f"Frame side rail {'L' if s < 0 else 'R'}", C1, "灰塑料", (fx - bx, fy1 - fy0 - 0.06, hz), (s * (fx + bx) / 2, (fy0 + fy1) / 2, zc), bev=0.008)
# 四角 45° 节点（R07/R21：机架四角切角，深灰臂座伸出）
SOCK = {}
for sx in (-1, 1):
    for sy in (-1, 1):
        cx, cy = sx * (fx - 0.01), (fy1 - 0.01) if sy > 0 else (fy0 + 0.01)
        pts = []
        for dz in (fz0 + 0.005, fz1 - 0.005):
            pts += [(cx - sx * 0.10, cy, dz), (cx, cy - sy * 0.10, dz), (cx + sx * 0.03, cy + sy * 0.03, dz), (cx - sx * 0.06, cy + sy * 0.02, dz), (cx + sx * 0.02, cy - sy * 0.06, dz)]
        hull(f"Frame corner node {sx:+d}{sy:+d}", C1, "灰塑料", pts, bev=0.006)
        SOCK[(sx, sy)] = Vector((cx + sx * 0.02, cy + sy * 0.02, P["arm_z"]))
# 侧板起落架卡扣（R05/R06/R07：黑色支架 + 橙色扳手，每侧两组）
for s in (-1, 1):
    for yy in (-0.095, 0.020):
        box("Gear latch bracket", C1, "黑塑料", (0.014, 0.055, 0.115), (s * (fx + 0.007), yy, zc - 0.005), bev=0.003)
        box("Gear latch lever", C1, "橙色", (0.008, 0.016, 0.050), (s * (fx + 0.017), yy, zc + 0.005), bev=0.003)
# 顶部小圆柱（R07/R21：前左、后右各一，天线/定位模块）
for (x, y) in ((-0.28, -0.150), (0.29, 0.115)):
    lathe("Top post", C1, "灰塑料", [(0, 0), (0.034, 0), (0.034, 0.045), (0.030, 0.052), (0.026, 0.060), (0, 0.061)], loc=(x, y, fz1))
    cyl("Top post base", C1, "灰塑料", 0.042, 0.012, loc=(x, y, fz1 + 0.006))

# ---------------- 02 电池（上插式，R07/R22/R23） ----------------
C2 = coll("02 | Battery")
bxw, b0, b1, bz0, bz1 = P["bat_x"], P["bat_y0"], P["bat_y1"], P["bat_z0"], P["bat_z1"]
box("Battery body", C2, "浅灰塑料", (2 * bxw, b1 - b0, bz1 - bz0), (0, (b0 + b1) / 2, (bz0 + bz1) / 2), bev=0.012, segs=3)
# 下部散热鳍（R03 机架下方可见）
fin = cached("batfin", lambda: me_box(0.006, 0.010, 0.10))
for k in range(17):
    x = -0.20 + k * 0.025
    for y, s in ((b0 - 0.004, -1), (b1 + 0.004, 1)):
        o = mkobj("Battery lower fin", fin, C2, None); o.location = (x, y, bz0 + 0.075)
fin.materials.append(M["灰塑料"])
# 顶部散热片区 + 中央标签条 + 提手 + 电量灯（R07）
tfin = cached("topfin", lambda: me_box(0.0035, b1 - b0 - 0.04, 0.020))
tfin.materials.append(M["灰塑料"])
for side in (-1, 1):
    for k in range(18):
        o = mkobj("Battery top fin", tfin, C2, None); o.location = (side * (0.055 + k * 0.009), (b0 + b1) / 2, bz1 + 0.010)
box("Battery top label strip", C2, "浅灰塑料", (0.11, b1 - b0 - 0.03, 0.012), (0, (b0 + b1) / 2, bz1 + 0.006), bev=0.003)
arc = [(math.sin(t) * 0.20, 0, bz1 + 0.012 + 0.040 * math.cos(t) ** 0.6) for t in np.linspace(-math.pi / 2, math.pi / 2, 21)]
h = sweep_rect("Battery handle", C2, "浅灰塑料", arc, 0.055, 0.010); h.location.y = (b0 + b1) / 2 + 0.01
box("Battery LED window", C2, "镜头黑", (0.075, 0.022, 0.006), (0, (b0 + b1) / 2 - 0.02, bz1 + 0.050), bev=0.002)
for k in range(5):
    box("Battery LED bar", C2, "LED绿", (0.007, 0.014, 0.003), (-0.018 + k * 0.010, (b0 + b1) / 2 - 0.02, bz1 + 0.0535), bev=0.0)
for sx in (-1, 1):
    for y in (b0 + 0.03, b1 - 0.03):
        box("Battery corner lock", C2, "灰塑料", (0.065, 0.055, 0.050), (sx * (bxw - 0.030), y, bz1 + 0.020), bev=0.006)
box("Battery lock tab", C2, "橙色", (0.022, 0.010, 0.030), (0.26, b1 + 0.035, fz1 + 0.012), bev=0.003)
box("Battery lock tab", C2, "橙色", (0.022, 0.010, 0.030), (0.26, b1 + 0.065, fz1 + 0.012), bev=0.003)

# ---------------- 03 前整流罩 + 雷达柱 + 视觉 ----------------
C3 = coll("03 | Front fairing, radar & vision")
rx, fx2, fyf, ftz, fbz = P["fair_rear_x"], P["fair_front_x"], P["fair_front_y"], P["fair_top_z"], P["fair_bot_z"]
# v6：整流罩按 R08 拆成四层 —— 上罩（分面金字塔）/ 中段面带（嵌相机）/ 下巴凸台（横筋+螺钉）/ 后缩下护板（两根黑杆、中缝）
SEAM = 0.668        # 上罩与面带的分缝高度：R08 分缝在相机仓上沿，R23 对应 z≈0.67  [图量][推定]
def sym(lst): return [(sx * x, y, z) for (x, y, z) in lst for sx in ((-1, 1) if x else (1,))]
# 内芯：深色，填住各层之间的缝，让分缝读成“黑线”
hull("Fairing inner core", C3, "黑塑料", sym([(rx - 0.012, -0.19, 0.735), (0.16, -0.33, 0.735), (0.05, -0.40, 0.735), (0.075, -0.435, 0.66), (0.18, -0.36, 0.66),
                                             (0.225, -0.27, 0.66), (0.07, -0.43, 0.56), (0.15, -0.37, 0.56), (0.15, -0.36, 0.47), (0.06, -0.39, 0.47), (rx - 0.012, -0.19, 0.48)]), bev=0.0)
# 第 1 层：上罩（中央梯形面 + 两侧斜面，向雷达柱收）
hull("Fairing upper cowl", C3, "灰塑料", sym([(rx, -0.185, ftz), (rx, -0.185, SEAM), (0.17, -0.33, ftz), (0.055, -0.415, ftz),
                                             (0.085, -0.448, SEAM), (0.19, -0.37, SEAM), (0.235, -0.27, SEAM)]), bev=0.004)
for sx in (-1, 1):
    cyl("Cowl seam screw", C3, "暗铝", 0.0065, 0.006, loc=(sx * 0.072, -0.449, SEAM + 0.008), rot=(rad(90), 0, 0), n=16)
    cyl("Cowl seam screw boss", C3, "灰塑料", 0.011, 0.003, loc=(sx * 0.072, -0.4465, SEAM + 0.008), rot=(rad(90), 0, 0), n=24)
# 分缝线（R08：上罩与面带之间一条深色缝，带两颗螺钉）
tube("Cowl seam line", C3, "黑塑料", [(sx_ * x, y - 0.0025 * (1 if abs(x) < 0.1 else 0.7), SEAM - 0.002) for sx_, x, y in
     [(-1, 0.238, -0.262), (-1, 0.192, -0.372), (-1, 0.087, -0.450), (1, 0.087, -0.450), (1, 0.192, -0.372), (1, 0.238, -0.262)]], 0.0018, kind="POLY")
# 第 2 层：面带（比上罩前凸约 4 mm，下角切角向下巴收）
BAND_T, BAND_B = SEAM - 0.004, 0.556
hull("Fairing face band", C3, "灰塑料", sym([(0.09, -0.453, BAND_T), (0.195, -0.376, BAND_T), (0.24, -0.276, BAND_T), (rx, -0.185, BAND_T),
                                            (0.10, -0.457, 0.61), (0.205, -0.38, 0.61), (0.075, -0.446, BAND_B), (0.115, -0.43, 0.508), (0.19, -0.352, 0.508),
                                            (0.228, -0.272, 0.532), (rx, -0.185, 0.532)]), bev=0.004)   # v7：下角切面向下延伸包住护板上沿（R08）
# 相机仓：黑色矩形仓嵌入面带正中，圆形镜头 + 左右弧形护边
CAMZ = 0.630   # 相机仓上沿紧贴分缝（R08）
box("Front camera housing", C3, "黑塑料", (0.112, 0.022, 0.050), (0, -0.452, CAMZ), bev=0.004)
box("Front camera recess shadow", C3, "镜头黑", (0.118, 0.006, 0.056), (0, -0.445, CAMZ), bev=0.001)
cyl("Front camera bezel", C3, "黑塑料", 0.020, 0.010, loc=(0, -0.466, CAMZ), rot=(rad(90), 0, 0), n=40, bev=0.002)
lathe("Front camera lens", C3, "镜头黑", [(0, 0.012), (0.006, 0.011), (0.011, 0.007), (0.013, 0)], n=40, loc=(0, -0.470, CAMZ)).rotation_euler = (rad(90), 0, 0)
for sx in (-1, 1):
    tube("Camera bezel arc", C3, "深灰塑料", [(sx * 0.024 * math.sin(t), -0.468, CAMZ + 0.024 * math.cos(t)) for t in np.linspace(rad(35), rad(145), 7)], 0.0022, res=6)
# 第 3 层：下巴凸台（前凸 ~1.5 cm，带横筋与两颗螺钉）
box("Fairing chin block", C3, "灰塑料", (0.190, 0.066, 0.076), (0, -0.437, 0.514), bev=0.010, segs=3)   # R08：宽≈相机仓 1.8 倍，高≈0.09
box("Chin rail", C3, "灰塑料", (0.150, 0.008, 0.010), (0, -0.474, 0.533), bev=0.002)
box("Chin rail groove", C3, "黑塑料", (0.150, 0.004, 0.003), (0, -0.471, 0.522), bev=0.0)
for sx in (-1, 1):
    cyl("Chin screw", C3, "暗铝", 0.0065, 0.006, loc=(sx * 0.082, -0.475, 0.533), rot=(rad(90), 0, 0), n=16)
    for xx in (0.025, 0.045):
        box("Chin rib", C3, "灰塑料", (0.004, 0.010, 0.016), (sx * xx, -0.472, 0.526), bev=0.0)
# 第 4 层：后缩下护板（R08 下巴下方：两根黑色下垂杆、中央走线槽）
box("Fairing lower guard", C3, "灰塑料", (0.34, 0.035, 0.070), (0, -0.385, fbz + 0.025), bev=0.010, segs=3)
box("Lower guard cable slot", C3, "黑塑料", (0.046, 0.006, 0.040), (0, -0.403, fbz + 0.002), bev=0.004)
for sx in (-1, 1):
    cyl("Guard rod grommet", C3, "黑塑料", 0.014, 0.006, loc=(sx * 0.13, -0.392, fbz - 0.010), n=24)
    rod("Guard rod", C3, "黑塑料", (sx * 0.13, -0.392, fbz - 0.005), (sx * 0.13, -0.385, fbz - 0.095), 0.0065, n=16)
# 两侧视觉模组（R08 左上：深灰壳 + 环形散热纹 + 紫色球面镜头，朝外前方）
for sx in (-1, 1):
    dvec = Vector((sx * math.cos(rad(35)), -math.sin(rad(35)), 0))
    E = empty("Side vision module", C3, (sx * 0.252, -0.215, 0.668), Vector((0, 0, 1)).rotation_difference(dvec).to_euler())
    box("Side vision housing", C3, "深灰塑料", (0.075, 0.105, 0.040), (0, 0, -0.012), bev=0.008, parent=E)
    lathe("Side vision ring", C3, "深灰塑料", [(0.020, 0.008), (0.031, 0.008), (0.031, 0.026), (0.020, 0.026)], n=48, parent=E)
    for k in range(20):
        t = 2 * math.pi * k / 20
        box("Side vision rib", C3, "黑塑料", (0.004, 0.003, 0.016), (0.032 * math.cos(t), 0.032 * math.sin(t), 0.017), rot=(0, 0, t), bev=0.0, parent=E)
    lathe("Side vision dome", C3, "镜头紫", [(0.022 * math.cos(a), 0.026 + 0.018 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 9)] + [(0, 0.044)], n=40, parent=E)
# 雷达柱（R01/R07/R23）：圆柱 + 圆顶边 + 前方两只小镜头 + 背后竖向接缝
cr_ = P["col_r"]; top = P["height"]
lathe("Radar column", C3, "灰塑料", [(0, P["col_z0"]), (cr_, P["col_z0"]), (cr_, top - 0.022), (cr_ - 0.004, top - 0.010), (cr_ - 0.014, top - 0.002), (cr_ - 0.03, top), (0, top)], n=72, loc=(0, P["col_y"], 0))
for a in (-38, 38):
    t = rad(a - 90); px, py = math.cos(t) * cr_, math.sin(t) * cr_
    cyl("Radar eye", C3, "镜头黑", 0.010, 0.006, loc=(px, P["col_y"] + py, top - 0.045), rot=(rad(90), 0, math.atan2(py, px) - rad(90)))
box("Radar rear seam", C3, "深灰塑料", (0.030, 0.012, top - P["col_z0"] - 0.05), (0, P["col_y"] + cr_ - 0.003, (top + P["col_z0"]) / 2 - 0.02), bev=0.003)

# ---------------- 04 药箱（SDF 网格，tank_sdf.py） ----------------
C4 = coll("04 | Spray tank")
d = np.load(os.path.join(WORK, "out", "tank_mesh.npz")); v, f = d["v"], d["f"]   # 先运行 tank_sdf.py
me = bpy.data.meshes.new("Spray tank"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
me.loops.add(f.size); me.loops.foreach_set("vertex_index", f[:, ::-1].ravel())
me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3)); me.update(); me.validate()
_n = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get("normal", _n); _c = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get("center", _c)
if (np.einsum("ij,ij->i", _n.reshape(-1, 3), _c.reshape(-1, 3) - v.mean(0))).mean() < 0: me.flip_normals()
tank = mkobj("Spray tank (SDF)", me, C4, "HDPE白", sm=True)
cy_, cz_ = P["tank_cap"]["y"], P["tank_tw"]["z1"]
bm = bmesh.new()
ring = [Vector(((P["tank_cap"]["r"] + 0.007 * math.cos(8 * t)) * math.cos(t), (P["tank_cap"]["r"] + 0.007 * math.cos(8 * t)) * math.sin(t), 0)) for t in np.linspace(0, 2 * math.pi, 97)[:-1]]
fb = bm.faces.new([bm.verts.new(p) for p in ring]); ext = bmesh.ops.extrude_face_region(bm, geom=[fb])
for vv in [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]: vv.co.z += 0.030
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); cm = bpy.data.meshes.new("cap"); bm.to_mesh(cm); bm.free()
cap = mkobj("Tank cap (8-lobe)", cm, C4, "深灰塑料"); cap.location = (0, cy_, cz_ - 0.006); bevel(cap, 0.004, 2, 30)
hull("Tank cap tab", C4, "橙色", [(x, y, z) for x in (-0.018, 0.018) for y in (-0.030, 0.030) for z in (0, 0.012)] + [(0, 0.045, 0), (0, 0.045, 0.012)], bev=0.003, loc=(0, cy_, cz_ + 0.024))
lathe("Tank front fitting", C4, "黑塑料", [(0, 0), (0.030, 0), (0.030, 0.03), (0.022, 0.04), (0, 0.04)], loc=(0, P["tank_tw"]["y0"] + 0.03, 0.70))

# ---------------- 05 起落架 ----------------
C5 = coll("05 | Landing gear")
TR = P["tube_r"]
for s in (-1, 1):
    X0, X1 = s * P["leg_x_top"], s * P["leg_x_bot"]
    for nm, top_, bot in (("front", P["leg_f_top"], P["leg_f_bot"]), ("rear", P["leg_r_top"], P["leg_r_bot"])):
        rod(f"Leg {nm}", C5, "黑塑料", (X0, top_[0], top_[1] + 0.02), (X1, bot[0], bot[1]), TR, n=24)
        hull(f"Leg top clamp {nm}", C5, "黑塑料", [(X0 + dx, top_[0] + dy, top_[1] + dz) for dx in (-0.025, 0.025) for dy in (-0.035, 0.035) for dz in (0.0, 0.07)], bev=0.008)
    tube("Skid U-tube", C5, "黑塑料", [(X1 + s * 0.01 * min(i, 13 - i) / 6, y, z) for i, (y, z) in enumerate(P["skid_pts"])], TR, res=14)
    # 下关节：前为套筒，后为球铰（R23/R03）
    fb_ = P["leg_f_bot"]; rb_ = P["leg_r_bot"]
    lathe("Front joint", C5, "黑塑料", [(0, -0.03), (0.026, -0.03), (0.030, 0.0), (0.026, 0.03), (0, 0.03)], loc=(X1, fb_[0], fb_[1]))
    o = bpy.data.objects.new("Rear ball joint", cached("ball", lambda: me_lathe([(0, -0.04), (0.028, -0.034), (0.040, 0), (0.028, 0.034), (0, 0.04)], 48)))
    C5.objects.link(o); o.location = (X1, rb_[0], rb_[1]); o.data.materials.append(M["黑塑料"]) if not o.data.materials else None
    # 侧横管（R23 y≈735）
    rod("Side rail", C5, "黑塑料", (X1, fb_[0], fb_[1] - 0.01), (X1, rb_[0], rb_[1]), 0.016, n=24)
fb_, rb_ = P["leg_f_bot"], P["leg_r_bot"]
rod("Front cross bar", C5, "黑塑料", (-P["leg_x_bot"], fb_[0], fb_[1] - 0.01), (P["leg_x_bot"], fb_[0], fb_[1] - 0.01), 0.016, n=24)
rod("Rear cross bar", C5, "黑塑料", (-P["leg_x_bot"], rb_[0], rb_[1]), (P["leg_x_bot"], rb_[0], rb_[1]), 0.016, n=24)
for s in (-1, 1):  # 横管管夹（R01/R09：每侧三片）
    for k in range(3):
        cyl("Cross bar clamp", C5, "黑塑料", 0.023, 0.010, loc=(s * (0.13 + k * 0.022), fb_[0], fb_[1] - 0.01), rot=(0, rad(90), 0))
        cyl("Cross bar clamp", C5, "黑塑料", 0.023, 0.010, loc=(s * (0.13 + k * 0.022), rb_[0], rb_[1]), rot=(0, rad(90), 0))

# ---------------- 06 机臂 + 07 共轴动力 ----------------
C6 = coll("06 | Arms (fold hinge, cooling sleeve, ESC)"); C7 = coll("07 | Coaxial motors & props")
AZ = P["arm_z"]; MR = P["motor_r"]
mu0, mu1 = P["motor_up"][0] - AZ, P["motor_up"][1] - AZ; mo0, mo1 = P["mount"][0] - AZ, P["mount"][1] - AZ
def build_blade_mesh(R, sign):
    ru = np.linspace(0.075, R, 26); rn = (ru - 0.075) / (R - 0.075)
    chord = np.interp(rn, [0, 0.06, 0.25, 0.6, 0.9, 1.0], [0.050, 0.075, 0.092, 0.072, 0.048, 0.030])
    twist = np.interp(rn, [0, 0.3, 1.0], [26, 15, 7]); tk = np.interp(rn, [0, 0.15, 1], [0.16, 0.11, 0.07])
    us = (1 - np.cos(np.linspace(0, math.pi, 13))) / 2
    bm = bmesh.new(); rings = []
    for r, c, tw, t in zip(ru, chord, twist, tk):
        yt = 5 * t * (0.2969 * np.sqrt(us) - 0.126 * us - 0.3516 * us ** 2 + 0.2843 * us ** 3 - 0.1036 * us ** 4)
        yc = np.where(us < 0.4, 0.05 * (0.8 * us - us ** 2) / 0.16, 0.05 * (0.2 + 0.8 * us - us ** 2) / 0.36)
        prof = [(u, a + b_) for u, a, b_ in zip(us, yc, yt)] + [(u, a - b_) for u, a, b_ in list(zip(us, yc, yt))[-2:0:-1]]
        ca, sa = math.cos(rad(tw)), math.sin(rad(tw)); ring = []
        for u, z in prof:
            y = (u - 0.3) * c * sign; zz = z * c
            ring.append(bm.verts.new((r, y * ca - zz * sa * sign, y * sa * sign + zz * ca)))
        rings.append(ring)
    n = len(rings[0])
    for a, b_ in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b_[(k + 1) % n], b_[k]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"blade_{sign}"); bm.to_mesh(me); bm.free(); smooth(me); me.materials.append(M["桨叶"]); return me
def motor_parts(E, tag):
    """在电机空物体 E（局部 +X 朝外）下建一套共轴动力：上下电机、电机座、电调、桨夹、四片桨。"""
    mot = cmesh("mot", lambda: me_lathe(
        [(0, mu0), (0.082, mu0), (0.086, mu0 + 0.004), (0.086, mu0 + 0.010), (0.083, mu0 + 0.012), (0.083, mu0 + 0.014), (MR, mu0 + 0.016),
         (MR, mu0 + 0.044), (0.084, mu0 + 0.046), (0.084, mu0 + 0.048), (0.079, mu0 + 0.048), (0.079, mu0 + 0.062), (0.101, mu0 + 0.062),
         (0.105, mu0 + 0.065), (0.105, mu0 + 0.068), (0.100, mu0 + 0.070), (0.060, mu0 + 0.071), (0.050, mu0 + 0.077), (0, mu0 + 0.078)], 72), "铝")
    up = bpy.data.objects.new(f"Motor {tag} upper", mot); C7.objects.link(up); up.parent = E
    lo = bpy.data.objects.new(f"Motor {tag} lower", mot); C7.objects.link(lo); lo.parent = E
    lo.scale = (1, 1, -0.88); lo.location.z = mo0 + 0.88 * mu0   # 下电机 = 上电机镜像，按 R23 压到 0.88 高
    # 散热窗格（R12：上下电机顶部一圈竖向格栅）
    vane = cmesh("vane", lambda: me_box(0.016, 0.004, 0.013), "暗铝")
    for k in range(24):
        t = 2 * math.pi * k / 24
        o = bpy.data.objects.new(f"Motor {tag} vane", vane); C7.objects.link(o); o.parent = E; o.location = (0.083 * math.cos(t), 0.083 * math.sin(t), mu0 + 0.055); o.rotation_euler = (0, 0, t)
        o = bpy.data.objects.new(f"Motor {tag} vane", vane); C7.objects.link(o); o.parent = E; o.location = (0.083 * math.cos(t), 0.083 * math.sin(t), mo0 + 0.88 * mu0 - 0.88 * (mu0 + 0.055)); o.rotation_euler = (0, 0, t)
    # 电机座（R20：黑色方块 + 外侧 X 形通风窗）
    box(f"Motor {tag} mount block", C7, "黑塑料", (0.150, 0.150, mo1 - mo0), (0, 0, (mo0 + mo1) / 2), bev=0.018, segs=3, parent=E)
    # 外侧面六边形压纹面板（R01/R02/R03 可见；R20 线框里的 X 形是内部结构，外观取六边形）
    cyl(f"Motor {tag} hex panel", C7, "深灰塑料", 0.042, 0.006, loc=(0.076, 0, (mo0 + mo1) / 2), rot=(0, rad(90), 0), n=6, bev=0.002, parent=E)
    cyl(f"Motor {tag} hex inner", C7, "黑塑料", 0.030, 0.004, loc=(0.080, 0, (mo0 + mo1) / 2), rot=(0, rad(90), 0), n=6, bev=0.0015, parent=E)
    for yy in (-0.078, 0.078):
        box(f"Motor {tag} phase terminal", C7, "灰塑料", (0.05, 0.010, 0.030), (0.0, yy, (mo0 + mo1) / 2 + 0.018), bev=0.002, parent=E)
        box(f"Motor {tag} phase terminal", C7, "灰塑料", (0.05, 0.010, 0.030), (0.0, yy, (mo0 + mo1) / 2 - 0.018), bev=0.002, parent=E)
    # 电调盒（R12：灰色带散热齿，位于机臂末端与电机座之间）
    box(f"Motor {tag} ESC", C6, "浅灰塑料", (0.150, 0.105, 0.120), (-0.150, 0, (mo0 + mo1) / 2), bev=0.008, segs=2, parent=E)
    for k in range(11):
        for s in (-1, 1):
            box(f"Motor {tag} ESC fin", C6, "灰塑料", (0.004, 0.008, 0.070), (-0.205 + k * 0.009, s * 0.055, (mo0 + mo1) / 2 + 0.012), bev=0.0, parent=E)
    box(f"Motor {tag} ESC plug", C6, "黑塑料", (0.020, 0.085, 0.100), (-0.232, 0, (mo0 + mo1) / 2), bev=0.004, parent=E)
    # 桨夹 + 桨（上、下各一副两叶）
    for lvl, zp, s_ in (("U", P["prop_up_z"] - AZ, 1), ("L", P["prop_lo_z"] - AZ, -1)):
        angs = P["blade_angles"][tag][0:2] if lvl == "U" else P["blade_angles"][tag][2:4]
        loc_a = [rad(a) - E.rotation_euler.z for a in angs]
        hub = empty(f"Prop {tag}{lvl} hub", C7, (0, 0, zp), (0, 0, loc_a[0]), parent=E)
        box(f"Prop {tag}{lvl} clamp bar", C7, "深灰塑料", (0.26, 0.052, 0.014), (0, 0, -s_ * 0.002), bev=0.005, parent=hub)
        for xx in (-0.088, 0.088):
            cyl(f"Prop {tag}{lvl} bolt", C7, "暗铝", 0.010, 0.008, loc=(xx, 0, s_ * 0.009), n=16, parent=hub)
        cyl(f"Prop {tag}{lvl} spinner", C7, "深灰塑料", 0.026, 0.012, loc=(0, 0, s_ * 0.010), n=32, parent=hub)
        bme = cached(f"blade{SPIN[tag] * s_}", lambda: build_blade_mesh(P["prop_r"], SPIN[tag] * s_))
        for k in range(2):
            o = bpy.data.objects.new(f"Prop {tag}{lvl} blade {k + 1}", bme); C7.objects.link(o); o.parent = hub; o.rotation_euler = (0, 0, loc_a[k] - loc_a[0])  # 折叠桨叶各自绕桨夹转，姿态按 R05
SPIN = {"FL": 1, "FR": -1, "RL": -1, "RR": 1}
PROP_ANG = {"FL": {"U": 25, "L": 80}, "FR": {"U": -30, "L": 35}, "RL": {"U": 60, "L": 5}, "RR": {"U": -15, "L": 50}}
mxy = P["motor_xy"]
for sx in (-1, 1):
    for sy in (-1, 1):
        tag = ("F" if sy < 0 else "R") + ("L" if sx < 0 else "R")
        m = Vector((sx * mxy, sy * mxy, AZ)); s0 = SOCK[(sx, sy)]; dvec = (m - s0); dvec.z = 0; dn = dvec.normalized()
        E = empty(f"Motor {tag} | arm hinge parent", C7, m, (0, 0, math.atan2(dn.y, dn.x)))
        motor_parts(E, tag)
        # 臂座锥套（深灰）
        rod(f"Arm {tag} socket sleeve", C6, "深灰塑料", s0 - dn * 0.02, s0 + dn * 0.11, 0.048, n=8, r2=0.036, bev=0.003)
        a0, a1 = s0 + dn * 0.10, m - dn * 0.240
        L = (a1 - a0).length
        rod(f"Arm {tag} carbon tube", C6, "碳纤维", a0, a1, P["arm_r"], n=40)
        # 折叠关节（R05/R06：约 40% 处，黑色铰链座 + 灰色套筒 + 螺栓）
        hp = a0 + (a1 - a0) * 0.38; ang = math.atan2(dn.y, dn.x)
        rod(f"Arm {tag} fold sleeve A", C6, "深灰塑料", hp - dn * 0.075, hp - dn * 0.01, 0.040, n=32, bev=0.003)
        rod(f"Arm {tag} fold sleeve B", C6, "深灰塑料", hp + dn * 0.01, hp + dn * 0.075, 0.040, n=32, bev=0.003)
        box(f"Arm {tag} fold hinge", C6, "黑塑料", (0.085, 0.075, 0.075), hp + Vector((0, 0, 0.012)), rot=(0, 0, ang), bev=0.010, segs=2)
        box(f"Arm {tag} fold lock lever", C6, "黑塑料", (0.12, 0.020, 0.018), hp + Vector((0, 0, 0.055)), rot=(0, 0, ang), bev=0.006)
        for s in (-1, 1):
            cyl(f"Arm {tag} hinge bolt", C6, "暗铝", 0.010, 0.008, loc=hp + Vector((-dn.y * s * 0.040, dn.x * s * 0.040, 0.012)), rot=(rad(90), 0, ang), n=16)
        # 散热套（R01/R03：电调前方黑色带鳍套筒）
        cp = a0 + (a1 - a0) * 0.80
        rod(f"Arm {tag} cooling sleeve", C6, "黑塑料", cp - dn * 0.075, cp + dn * 0.075, 0.040, n=32, bev=0.003)
        fin_me = cmesh("armfin", lambda: me_box(0.14, 0.004, 0.016), "黑塑料")
        for k in range(10):
            t = 2 * math.pi * k / 10
            o = bpy.data.objects.new(f"Arm {tag} cooling fin", fin_me); C6.objects.link(o)
            o.matrix_world = Matrix.Translation(cp) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(t, 4, "X") @ Matrix.Translation((0, 0, 0.046))
        rod(f"Arm {tag} end clamp", C6, "黑塑料", a1 - dn * 0.03, a1 + dn * 0.005, 0.038, n=32, bev=0.003)

# ---------------- 08 喷洒系统 ----------------
C8 = coll("08 | Spraying (booms, nozzles, pump, hoses)")
ex, ey = P["boom_end"]; bz = P["leg_r_bot"][1]
for s in (-1, 1):
    st = Vector((s * P["leg_x_bot"], P["leg_r_bot"][0], bz)); en = Vector((s * ex, ey, bz + 0.01))
    dn = (en - st).normalized(); ang = math.atan2(dn.y, dn.x)
    hull("Boom root fitting", C8, "黑塑料", [st + Vector(p) for p in ((-0.03, -0.03, -0.035), (0.03, -0.03, -0.035), (-0.03, 0.03, -0.035), (0.03, 0.03, -0.035), (0, 0, 0.045))] + [st + dn * 0.12 + Vector((0, 0, z)) for z in (-0.02, 0.02)], bev=0.008)
    rod("Spray boom", C8, "黑塑料", st + dn * 0.10, en - dn * 0.10, P["boom_r"], n=24)
    rod("Spray boom sleeve", C8, "黑塑料", st + dn * 0.10, st + dn * 0.22, 0.022, n=24, bev=0.003)
    hull("Nozzle head fairing", C8, "黑塑料", [en - dn * 0.14 + Vector((0, 0, z)) for z in (-0.018, 0.018)] + [en - dn * 0.14 + Vector((-dn.y * w, dn.x * w, 0)) for w in (-0.02, 0.02)] +
         [en + Vector((-dn.y * w, dn.x * w, z)) for w in (-0.032, 0.032) for z in (-0.035, 0.03)] + [en + dn * 0.035 + Vector((0, 0, z)) for z in (-0.035, 0.02)], bev=0.008)
    nz = en + dn * 0.005 + Vector((0, 0, -0.035))
    lathe("Centrifugal nozzle", C8, "黑塑料", [(0, 0), (0.030, 0), (0.036, -0.010), (0.038, -0.030), (0.038, -0.075), (0.033, -0.095), (0.020, -0.100), (0, -0.100)], loc=nz)
    lathe("Nozzle orange band", C8, "橙色", [(0.0385, -0.038), (0.0395, -0.040), (0.0395, -0.054), (0.0385, -0.056)], loc=nz)
    lathe("Atomizer disc", C8, "铝", [(0, -0.100), (0.018, -0.102), (0.020, -0.108), (0.006, -0.112), (0, -0.112)], loc=nz)
    tube("Boom hose", C8, "软管", [tuple(st + Vector((0, 0, -0.03))), tuple(st + dn * 0.3 + Vector((0, 0, -0.022))), tuple(en - dn * 0.12 + Vector((0, 0, -0.022))), tuple(nz + Vector((0, 0, -0.03)) - dn * 0.04)], 0.005, res=8)
# 泵组（R09：箱底两只泵 + 中间分配阀 + 托架）
py_ = P["pump_y"]
box("Pump bracket", C8, "黑塑料", (0.36, 0.11, 0.012), (0, py_, 0.140), bev=0.004)
for s in (-1, 1):
    rod("Impeller pump", C8, "黑塑料", (s * 0.04, py_, 0.090), (s * 0.17, py_, 0.090), 0.042, n=32, bev=0.004)
    rod("Pump end cap", C8, "黑塑料", (s * 0.17, py_, 0.090), (s * 0.19, py_, 0.090), 0.036, n=32, bev=0.003)
    rod("Pump inlet", C8, "黑塑料", (s * 0.10, py_ - 0.02, 0.13), (s * 0.10, py_ - 0.02, 0.17), 0.012, n=16)
    tube("Pump hose", C8, "软管", [(s * 0.17, py_, 0.12), (s * 0.24, py_ + 0.05, 0.17), (s * 0.29, P["leg_r_bot"][0] - 0.02, P["leg_r_bot"][1] - 0.02)], 0.006, res=8)
lathe("Flow valve", C8, "黑塑料", [(0, -0.04), (0.030, -0.035), (0.036, 0), (0.030, 0.035), (0, 0.04)], loc=(0, py_, 0.090))
# 前 LED 灯板（R01：前横管下方 2×5 白灯）
fb_ = P["leg_f_bot"]
box("Front light panel", C8, "黑塑料", (0.135, 0.022, 0.058), (0, fb_[0] + 0.035, 0.165), bev=0.004)
for i in range(5):
    for j in range(2):
        box("Front LED", C8, "LED白", (0.012, 0.004, 0.010), (-0.044 + i * 0.022, fb_[0] + 0.0225, 0.180 - j * 0.026), bev=0.001)


# ---------------- 09 细节：箱体软管、前线缆、机架螺栓（R09/R01/R07） ----------------
C9 = coll("09 | Details (hoses, cable, fasteners)")
for s in (-1, 1):
    tube("Tank rear hose", C9, "软管", [(s * 0.030, 0.418, 0.70), (s * 0.030, 0.426, 0.50), (s * 0.034, 0.402, 0.33), (s * 0.05, 0.318, 0.205), (s * 0.075, 0.205, 0.140), (s * 0.10, P["pump_y"] - 0.02, 0.135)], 0.0065, res=10)
tube("Front cable", C9, "黑塑料", [(0, -0.40, 0.47), (0, -0.312, 0.41), (0, -0.316, 0.26), (0, -0.30, 0.20)], 0.004, res=8)
bolt = cmesh("bolt", lambda: me_cyl(0.0065, 0.005, 16), "暗铝")
for sx in (-1, 1):
    for sy in (-1, 1):
        cx, cy = sx * (fx - 0.06), (fy1 - 0.04) if sy > 0 else (fy0 + 0.05)
        for dx, dy in ((0, 0), (-sx * 0.035, 0), (0, -sy * 0.03)):
            o = bpy.data.objects.new("Frame bolt", bolt); C9.objects.link(o); o.location = (cx + dx, cy + dy, fz1 + 0.002)
for x in np.linspace(-0.2, 0.2, 5):
    o = bpy.data.objects.new("Frame bolt", bolt); C9.objects.link(o); o.location = (x, fy1 - 0.018, fz1 + 0.002)

# ---------------- 摄影棚、相机 ----------------
CS = coll("STUDIO | cameras & lights")
def cam(name, loc, look=None, rot=None, lens=50, ortho=None):
    cd = bpy.data.cameras.new(name)
    if ortho: cd.type = "ORTHO"; cd.ortho_scale = ortho
    else: cd.lens = lens
    cd.clip_end = 100; o = bpy.data.objects.new(name, cd); CS.objects.link(o); o.location = loc
    if look is not None: o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    else: o.rotation_euler = rot
    return o
K05, K23 = 0.002477, 0.001071
cam("REF R05 top ortho", ((960 - 1003) * K05, (526 - 540) * K05, 6), rot=(0, 0, 0), ortho=1920 * K05)
cam("REF R23 side ortho", (6, (960 - 1062) * K23, (940 - 540) * K23), rot=(rad(90), 0, rad(90)), ortho=1920 * K23)
cam("VIEW face close (R08-like)", (0.0, -1.30, 0.46), look=(0, -0.3, 0.60), lens=50)
cam("VIEW front (R01-like)", (0.1, -3.1, 0.95), look=(0, 0, 0.45), lens=32)
cam("VIEW side (R03-like)", (6.6, -0.15, 0.95), look=(0, -0.05, 0.50), lens=62)
cam("VIEW three-quarter (R15-like)", (2.5, -4.4, 1.05), look=(0, -0.05, 0.47), lens=45)
cj = json.load(open(os.path.join(WORK, "cams.json")))["cams"]["CAM 01 | Front three quarter"]   # 公开工程 CAM 01 的位置，只用于同机位对比
c1 = cam("CAM 01 | Front three quarter (orig cam)", (0, 0, 0), rot=(0, 0, 0), lens=cj["lens"]); c1.matrix_world = Matrix(cj["matrix"]); c1.data.sensor_width = cj["sensor"]
for n_, loc, e, sz in (("Key softbox", (3.5, -4.0, 5.0), 380, 4.0), ("Fill card", (-5.0, -2.0, 2.5), 130, 4.0), ("Rim strip", (0.5, 5.0, 5.5), 240, 2.0), ("Under bounce", (0, -1.0, -3.0), 35, 6.0), ("Front softbox", (0.8, -6.0, 1.3), 170, 4.0)):
    ld = bpy.data.lights.new(n_, "AREA"); ld.energy = e; ld.size = sz; lo = bpy.data.objects.new(n_, ld); CS.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
sc.world = bpy.data.worlds.new("Studio grey"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.42, 0.43, 1); sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.45
sc.render.engine = "CYCLES"; sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080

bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
dg = bpy.context.evaluated_depsgraph_get()
model = [o for o in ROOT.all_objects if not o.users_collection[0].name.startswith("STUDIO")]
nv = 0
for o in model:
    if o.type in ("MESH", "CURVE"):
        e = o.evaluated_get(dg); m_ = e.to_mesh(); nv += len(m_.vertices); e.to_mesh_clear()
json.dump({"objects": len(model), "mesh_objects": len([o for o in model if o.type in ("MESH", "CURVE")]), "vertices_evaluated": nv,
           "materials": len([m for m in bpy.data.materials if m.users])}, open(STATS, "w"), indent=1)
print("PROTO DONE", len(model), nv)
