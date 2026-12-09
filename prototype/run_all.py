# -*- coding: utf-8 -*-
"""一键运行 + 自动验收（Windows / macOS / Linux）。在任意目录运行均可，输出都写进 prototype/out/。

  python run_all.py                       路线 A：用本目录的生成器重建原型机，并按 expected.json 验收
  python run_all.py --final               同上，另外做 6 个机位的成品渲染（需要较长时间）
  python run_all.py --check 模型.blend    路线 B：验收你自己建的模型（剪影 IoU、尺寸、文字对象）

Blender 路径依次取：--blender 参数、环境变量 BLENDER、PATH 里的 blender、各系统默认安装位置。
退出码：0 = 通过，1 = 未通过，2 = 环境问题（缺 Blender 或 Python 库）。"""
import argparse, glob, json, os, re, shutil, subprocess, sys, time
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(errors="replace")
    except AttributeError: pass
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
PY = sys.executable


def find_blender(arg):
    cands = [arg, os.environ.get("BLENDER"), shutil.which("blender")]
    cands += sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender *\blender.exe"), reverse=True)
    cands += ["/Applications/Blender.app/Contents/MacOS/Blender"]
    cands += sorted(glob.glob("/opt/blender*/blender") + glob.glob(os.path.expanduser("~/blender*/blender")), reverse=True)
    for c in cands:
        if c and os.path.isfile(c): return c
    return None


def blender_version(b):
    r = subprocess.run([b, "-b", "--factory-startup", "--version"], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    m = re.search(r"Blender (\d+)\.(\d+)(?:\.(\d+))?", r.stdout)
    return tuple(int(x or 0) for x in m.groups()) if m else None


def step(title, cmd, log):
    t0 = time.time(); print(f"\n== {title}\n   {' '.join(cmd)}", flush=True)
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="ignore", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"})
    log.write(f"\n===== {title}\n$ {' '.join(cmd)}\n{r.stdout}\n{r.stderr}\n")
    lines = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
    tail = lines if "验收" in title else lines[-3:]
    for l in tail: print("   " + l[:240])
    if r.returncode != 0 or "Traceback" in r.stdout + r.stderr or "Error: Python" in r.stdout + r.stderr:
        print(f"   [FAIL] 失败（{time.time() - t0:.1f} s），完整输出见 out/run_all.log"); sys.exit(1)
    print(f"   [OK] {time.time() - t0:.1f} s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender"); ap.add_argument("--final", action="store_true")
    ap.add_argument("--check", metavar="BLEND", help="验收自己建的模型（路线 B）")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    # 环境检查
    miss = []
    for mod in ("numpy", "scipy", "skimage", "PIL"):
        try: __import__(mod)
        except ImportError: miss.append(mod)
    if miss:
        print("缺少 Python 库：", ", ".join(miss), "\n请先运行：", f'"{PY}" -m pip install numpy scipy scikit-image pillow'); sys.exit(2)
    b = find_blender(a.blender)
    if not b:
        print("找不到 Blender。用 --blender <路径> 指定，或设置环境变量 BLENDER。需要 Blender 5.2 或更新版本。"); sys.exit(2)
    ver = blender_version(b)
    print("Blender:", b, "版本", ".".join(map(str, ver)) if ver else "未知")
    if ver and ver[:2] < (5, 2):
        print("[注意] 脚本在 Blender 5.2 上测试；更早的版本里材质节点的输入名不同，可能报错或结果不同。")
    import numpy, scipy, skimage, PIL
    env = {"python": sys.version.split()[0], "numpy": numpy.__version__, "scipy": scipy.__version__,
           "scikit-image": skimage.__version__, "pillow": PIL.__version__, "blender": ".".join(map(str, ver)) if ver else None}
    json.dump(env, open(os.path.join(OUT, "env.json"), "w"), indent=1)

    with open(os.path.join(OUT, "run_all.log"), "w", encoding="utf-8") as log:
        step("1 抽参考剪影", [PY, "make_masks.py"], log)
        if a.check:
            blend = os.path.abspath(a.check); pre = os.path.join(OUT, "check")
            step("2 渲染你的模型的剪影并统计", [b, "-b", "--factory-startup", blend, "--python", "silhouette.py", "--", pre], log)
            step("3 剪影比对", [PY, "compare.py", pre, "my-model"], log)
            step("4 验收（路线 B）", [PY, "verify.py", "B", pre], log)
        else:
            step("2 量桨叶角度", [PY, "measure_blades.py"], log)
            step("3 生成药箱网格", [PY, "tank_sdf.py", "0.005"], log)
            step("4 生成整机", [b, "-b", "--factory-startup", "--python", "proto_build.py"], log)
            pre = os.path.join(OUT, "t")
            step("5 渲染剪影并统计", [b, "-b", "--factory-startup", os.path.join(OUT, "T100_prototype.blend"), "--python", "silhouette.py", "--", pre], log)
            step("6 剪影比对", [PY, "compare.py", pre, "prototype"], log)
            if a.final:
                step("7 成品渲染（6 个机位）", [b, "-b", "--factory-startup", os.path.join(OUT, "T100_prototype.blend"), "--python", "render_final.py", "--", os.path.join(OUT, "final")], log)
            step("验收（路线 A）", [PY, "verify.py", "A", pre], log)
    rep = os.path.join(OUT, "verify_B.json" if a.check else "verify_A.json")
    print("\n全部通过。报告：", rep)


if __name__ == "__main__":
    main()
