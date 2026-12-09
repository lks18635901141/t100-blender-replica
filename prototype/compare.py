# 用法: python compare.py <渲染前缀> <版本名>  → 输出 IoU 与叠图
import sys, json, numpy as np
import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__)); OUTD = _os.path.join(HERE, "out"); _os.makedirs(OUTD, exist_ok=True)
REF = _os.path.join(HERE, "..", "references")
from PIL import Image, ImageDraw, ImageFont
def _font(size):
    """标注字体：依次找 Noto Sans SC / 微软雅黑 / 黑体，都没有就用 Pillow 默认字体（中文会显示成方块，不影响 IoU）。"""
    for p in ("C:/Windows/Fonts/NotoSansSC-VF.ttf", "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/System/Library/Fonts/PingFang.ttc"):
        if _os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()
from scipy import ndimage as nd
pre, ver = sys.argv[1], sys.argv[2]
R = REF
f = _font(34)
res = {}
crops = {"05": (800, 330, 1220, 740), "23": (480, 0, 1500, 960)}
tiles = []
for k in ("05", "23"):
    ref = np.asarray(Image.open(_os.path.join(OUTD, f"mask_R{k}.png"))) > 128
    if k == "23": ref = nd.binary_closing(ref, iterations=3)
    sil = np.asarray(Image.open(f"{pre}_sil{k}.png").convert("L")) > 128
    iou = (ref & sil).sum() / max((ref | sil).sum(), 1)
    x0, y0, x1, y1 = crops[k]; rc, sc_ = ref[y0:y1, x0:x1], sil[y0:y1, x0:x1]
    iou_b = (rc & sc_).sum() / max((rc | sc_).sum(), 1)
    res[f"R{k}"] = {"IoU_全图": round(float(iou), 3), "IoU_机身区": round(float(iou_b), 3)}
    img = np.asarray(Image.open(_os.path.join(R, f"R{k}.png")).convert("L")).astype(float)
    out = np.zeros((*ref.shape, 3)); base = (img / 255 * 0.35 + 0.1)[..., None]
    out[:] = base * 255
    out[ref & sil] = [210, 210, 210]; out[ref & ~sil] = [60, 140, 255]; out[~ref & sil] = [255, 120, 30]
    im = Image.fromarray(out.astype(np.uint8)); d = ImageDraw.Draw(im)
    d.text((20, 16), f"{ver}  R{k}  IoU 全图 {iou:.3f} / 机身区 {iou_b:.3f}   蓝=参考有我缺  橙=我多出", font=f, fill=(255, 255, 255))
    tiles.append(im)
can = Image.new("RGB", (1920, 2160)); can.paste(tiles[0], (0, 0)); can.paste(tiles[1], (0, 1080))
can.resize((1440, 1620)).save(f"{pre}_overlay.jpg", quality=88)
json.dump(res, open(f"{pre}_iou.json", "w", encoding="utf-8"), ensure_ascii=False)
print(ver, res)
