# -*- coding: utf-8 -*-
"""从参考图抽剪影，供 compare.py 算重合度（IoU）。
R05：顶视渲染，浅灰底（RGB 204）。与背景差 > 9 的像素算物体。
R23：侧视线框，黑底。亮且不饱和的像素算物体（排除 Blender 彩色坐标轴和暗网格）；不填洞，因为脚架 U 环、桨间空隙本来就是空的。
输出 out/mask_R05.png、out/mask_R23.png。"""
import os, numpy as np
from PIL import Image
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__)); OUTD = os.path.join(HERE, "out"); os.makedirs(OUTD, exist_ok=True)
REF = os.path.join(HERE, "..", "references")

def keep_big(m, n):
    lab, k = nd.label(m); sizes = nd.sum(m, lab, range(1, k + 1)); return np.isin(lab, 1 + np.where(sizes > n)[0])

a = np.asarray(Image.open(os.path.join(REF, "R05.png")).convert("RGB")).astype(int)
m5 = np.abs(a - 204).max(2) > 9
m5 = nd.binary_opening(m5, iterations=1); m5 = nd.binary_closing(m5, iterations=3); m5 = nd.binary_fill_holes(m5); m5 = keep_big(m5, 400)

b = np.asarray(Image.open(os.path.join(REF, "R23.png")).convert("RGB")).astype(int)
m23 = (b.mean(2) > 70) & (b.max(2) - b.min(2) < 40)
m23 = nd.binary_closing(m23, iterations=2); m23 = nd.binary_opening(m23, iterations=1); m23 = keep_big(m23, 300)

for n, m in (("R05", m5), ("R23", m23)):
    Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(OUTD, f"mask_{n}.png"))
print("MASKS R05 %.3f  R23 %.3f" % (m5.mean(), m23.mean()))
