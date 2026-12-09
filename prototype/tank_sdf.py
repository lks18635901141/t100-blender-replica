# -*- coding: utf-8 -*-
"""药箱：用有符号距离场（两个圆角盒的平滑并集 + 后下倒角 + 前/后面中缝）建模，再用 marching cubes 出网格。
尺寸全部来自 params.py（R23 侧视轮廓、R05 顶宽、R01/R09 双瓣中缝）。输出 tank_mesh.npz，供 Blender 脚本读取。"""
import numpy as np, sys
import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__)); OUTD = _os.path.join(HERE, "out"); _os.makedirs(OUTD, exist_ok=True)
REF = _os.path.join(HERE, "..", "references")
from skimage.measure import marching_cubes
sys.path.insert(0, HERE); from params import P
VOX = float(sys.argv[1]) if len(sys.argv) > 1 else 0.005
def rbox(X, Y, Z, d):
    c = np.array([0, (d["y0"] + d["y1"]) / 2, (d["z0"] + d["z1"]) / 2]); h = np.array([d["x"], (d["y1"] - d["y0"]) / 2, (d["z1"] - d["z0"]) / 2]) - d["r"]
    qx, qy, qz = np.abs(X - c[0]) - h[0], np.abs(Y - c[1]) - h[1], np.abs(Z - c[2]) - h[2]
    out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
    return out + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - d["r"]
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
lo, tw = P["tank_lo"], P["tank_tw"]
xs = np.arange(-0.33, 0.33, VOX); ys = np.arange(lo["y0"] - 0.03, lo["y1"] + 0.03, VOX); zs = np.arange(lo["z0"] - 0.03, tw["z1"] + 0.03, VOX)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
d = smin(smin(rbox(X, Y, Z, lo), rbox(X, Y, Z, tw), 0.09), rbox(X, Y, Z, P["tank_fill"]), 0.06)                 # 下段 + 后塔，k=0.09 形成 R23 上看到的大圆角过渡
n = np.array([0.7745, -0.6325]); d = smax(d, n[0] * Y + n[1] * Z - 0.070, 0.06)   # 后下倒角：过 R23 (1300,735)…(1451,565)，给后横管留位
# 下段顶面略向前下倾（R23 前上角 0.423 → 中部 0.428），侧面中部微鼓：用 X 方向的缓和收腰
d = d + 0.012 * np.clip((Z - 0.43) / 0.3, 0, 1) * (np.abs(X) / lo["x"]) ** 4
# 中缝：前面（R01）和后塔背面（R09）各一条竖向凹槽，形成双瓣
gf = np.maximum(np.abs(X) - 0.022, np.maximum(Y - (lo["y0"] + 0.06), np.abs(Z - 0.30) - 0.12))
gr = np.maximum(np.abs(X) - 0.016, np.maximum((tw["y1"] - 0.035) - Y, np.abs(Z - 0.47) - 0.21))
d = smax(d, -np.minimum(gf, gr), 0.05)
v, f, nn, _ = marching_cubes(d, 0.0, spacing=(VOX, VOX, VOX))
v += np.array([xs[0], ys[0], zs[0]])
np.savez_compressed(_os.path.join(OUTD, "tank_mesh.npz"), v=v.astype(np.float32), f=f.astype(np.int32))
print("TANK", len(v), len(f), v.min(0).round(3), v.max(0).round(3))
