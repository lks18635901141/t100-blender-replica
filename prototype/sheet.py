import sys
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
pre, ver = sys.argv[1], sys.argv[2]
R = REF
f = _font(26)
pairs = [("R01", "front"), ("R03", "side"), ("R05", "top"), ("R15", "q34")]
W, H = 960, 540; can = Image.new("RGB", (W * 2, H * len(pairs)), (204, 204, 204)); d = ImageDraw.Draw(can)
for i, (r, k) in enumerate(pairs):
    ref = Image.open(_os.path.join(R, f"{r}.png")).convert("RGB").resize((W, H))
    im = Image.open(f"{pre}_{k}.png").convert("RGBA"); bg = Image.new("RGBA", im.size, (204, 204, 204, 255)); bg.alpha_composite(im)
    can.paste(ref, (0, i * H)); can.paste(bg.convert("RGB").resize((W, H)), (W, i * H))
    d.text((10, i * H + 8), f"参考 {r}", font=f, fill=(200, 60, 0)); d.text((W + 10, i * H + 8), f"原型 {ver}（近似机位）", font=f, fill=(200, 60, 0))
can.save(f"{pre}_sheet.jpg", quality=86)
