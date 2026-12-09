# -*- coding: utf-8 -*-
"""从 R05 顶视剪影量每片桨叶的方位角。
做法：以电机中心为圆心，取半径 150–330 px 环带内的物体像素，统计角度直方图，取峰值；
再去掉指向机身的那个峰（那是机臂，不是桨叶），留 4 个：前 2 个给上桨，后 2 个给下桨。
输出 out/r05_blade_angles.json（角度按图像坐标：0° 向右，逆时针）。需要先运行 make_masks.py。
仓库附带的 prototype/r05_blade_angles.json 是作者量出的结果，生成模型时读取它；本脚本只写 out/，不覆盖附带文件，
verify.py 会检查两者是否一致。"""
import os, json, numpy as np
from PIL import Image
from scipy.signal import find_peaks
HERE = os.path.dirname(os.path.abspath(__file__))
m = np.asarray(Image.open(os.path.join(HERE, "out", "mask_R05.png"))) > 128
yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
MOT = {"RL": (633, 218), "RR": (1378, 215), "FL": (668, 832), "FR": (1340, 838)}   # R05 上量出的四个电机中心（像素）
ARM = {"RL": 315, "RR": 225, "FL": 45, "FR": 135}                                  # 从电机看机身的方向，即机臂
out = {}
for t, (cx, cy) in MOT.items():
    dx, dy = xx - cx, yy - cy; r = np.hypot(dx, dy); sel = m & (r > 150) & (r < 330)
    ang = (np.degrees(np.arctan2(-dy[sel], dx[sel])) + 360) % 360
    h, _ = np.histogram(ang, bins=360, range=(0, 360))
    h = np.convolve(np.r_[h[-5:], h, h[:5]], np.ones(5) / 5, "same")[5:-5]
    pk, _ = find_peaks(np.r_[h, h[:10]], distance=15, prominence=5)
    pk = sorted({int(p % 360) for p in pk}, key=lambda p: -h[p])[:5]
    out[t] = [p for p in pk if min(abs(p - ARM[t]) % 360, 360 - abs(p - ARM[t]) % 360) > 14][:4]
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
json.dump(out, open(os.path.join(HERE, "out", "r05_blade_angles.json"), "w"))
print(out)
