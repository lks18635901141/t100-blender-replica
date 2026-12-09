# -*- coding: utf-8 -*-
"""自动验收。标准写在 expected.json 里。
  python verify.py A out/t        路线 A：重建的原型机应与作者结果一致（允许很小的容差）
  python verify.py B out/check    路线 B：自己建的模型要达到的下限
需要先有 <前缀>_iou.json（compare.py）和 <前缀>_stats.json（silhouette.py）。
输出 out/verify_A.json 或 out/verify_B.json；全部通过时退出码 0，否则 1。"""
import json, os, sys

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(errors="replace")
    except AttributeError: pass
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
mode, pre = sys.argv[1].upper(), sys.argv[2]
E = json.load(open(os.path.join(HERE, "expected.json"), encoding="utf-8"))[mode]
iou = json.load(open(f"{pre}_iou.json", encoding="utf-8"))
st = json.load(open(f"{pre}_stats.json", encoding="utf-8"))
rows = []


def check(name, value, ok, want):
    rows.append({"项": name, "实际": value, "要求": want, "结果": "通过" if ok else "未通过"})


IOU = {"顶视 R05 机身区 IoU": iou["R05"]["IoU_机身区"], "侧视 R23 全图 IoU": iou["R23"]["IoU_全图"], "侧视 R23 机身区 IoU": iou["R23"]["IoU_机身区"]}
sz = st["size_xyz_m"]

if mode == "A":
    tol = E["iou_tol"]
    for k, v in IOU.items():
        t = E["iou"][k]; check(k, v, abs(v - t) <= tol, f"{t} ± {tol}")
    ps = json.load(open(os.path.join(OUT, "T100_prototype_stats.json")))
    for k in ("objects", "mesh_objects", "materials"):
        check(f"生成器统计 {k}", ps[k], ps[k] == E["stats"][k], f"= {E['stats'][k]}")
    t = E["stats"]["vertices_evaluated"]; r = E["vertices_rel_tol"]
    check("生成器统计 vertices_evaluated", ps["vertices_evaluated"], abs(ps["vertices_evaluated"] - t) <= t * r,
          f"{t} ± {r:.1%}（药箱网格随 scikit-image 版本可能有微小差异）")
    ang = json.load(open(os.path.join(OUT, "r05_blade_angles.json")))
    check("R05 桨叶角度（本机重新量取，out/）", ang, ang == E["blade_angles"], "与作者结果一致")
    pk = json.load(open(os.path.join(HERE, "r05_blade_angles.json")))
    check("R05 桨叶角度（仓库附带文件，生成模型时读取）", pk, pk == E["blade_angles"], "未被改动")
    for i, ax in enumerate("XYZ"):
        t = E["size_xyz_m"][i]; check(f"包围盒 {ax} 向尺寸 (m)", sz[i], abs(sz[i] - t) <= 0.01, f"{t} ± 0.01")
else:
    for k, v in IOU.items():
        t = E["iou_min"][k]; check(k, v, v >= t, f"≥ {t}")
    for i, ax in enumerate("XYZ"):
        lo, hi = E["size_xyz_m"][i]; check(f"包围盒 {ax} 向尺寸 (m)", sz[i], lo <= sz[i] <= hi, f"{lo} ~ {hi}")
    zmin = st["bbox_min"][2]; lo, hi = E["ground_z_m"]; check("最低点 Z（应落在地面）", zmin, lo <= zmin <= hi, f"{lo} ~ {hi}")
    check("模型对象数", st["objects"], st["objects"] >= E["objects_min"], f"≥ {E['objects_min']}（按系统拆分，不是一整块）")
check("文字对象数（不建任何字样和标志）", st["text_objects"], st["text_objects"] == 0, "= 0")

ok = all(r["结果"] == "通过" for r in rows)
json.dump({"mode": mode, "passed": ok, "checks": rows}, open(os.path.join(OUT, f"verify_{mode}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
w = max(len(r["项"]) for r in rows)
for r in rows:
    print(f"{'[OK]' if r['结果'] == '通过' else '[FAIL]'} {r['项']:<{w}}  实际 {r['实际']}  要求 {r['要求']}")
print("VERIFY", mode, "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
