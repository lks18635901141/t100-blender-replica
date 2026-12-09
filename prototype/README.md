# prototype/：从参考图生成原型机的脚本

配合 [08 实操：从 26 张参考图生成原型机](../docs/08_实操_从参考图生成原型机.md) 使用。这些脚本从空白 Blender 场景出发，只用 `../references/` 里的参考图量出的尺寸和 3 个公开规格数，生成一台 9 个系统齐全的 T100 外观原型机（v1.1：741 个对象，约 13.2 万顶点）。

> 本项目是基于参考资料的外观复刻和概念建模，不是 DJI 官方项目、原厂设计或制造级 CAD。脚本里的尺寸分三类标注：`[规格]` 公开规格，`[R05]`/`[R23]` 等从参考图量出，`[推定]` 参考图看不到或互相矛盾时的取值。

## 文件

| 文件 | 作用 | 运行环境 |
|---|---|---|
| `params.py` | 全部尺寸参数，每个参数注明来源 | 被其他脚本导入 |
| `make_masks.py` | 从 R05、R23 抽出参考剪影 → `out/mask_R05.png`、`out/mask_R23.png` | Python |
| `measure_blades.py` | 从 R05 剪影量 16 片桨叶的方位角 → `out/r05_blade_angles.json`（不覆盖附带文件） | Python |
| `r05_blade_angles.json` | 作者量出的桨叶角度，生成模型时读取；`verify.py` 检查重新量取的结果与它一致 | 被 `params.py` 读取 |
| `tank_sdf.py` | 药箱：有符号距离场 + marching cubes → `out/tank_mesh.npz` | Python |
| `proto_build.py` | 整机生成器，9 个系统各一个集合 → `out/T100_prototype.blend` | Blender |
| `cams.json` | 公开工程 `CAM 01` 的相机矩阵，只用来做同机位对比 | 被 `proto_build.py` 读取 |
| `render_proto.py` | 剪影渲染（Workbench）和预览渲染（Cycles，半分辨率）；剪影部分与 `silhouette.py` 结果相同，验收用后者 | Blender |
| `compare.py` | 剪影比对：IoU + 蓝橙叠图 | Python |
| `sheet.py` | 参考图与模型并排对照图 | Python |
| `render_final.py` | 成品渲染（160 采样，6 个机位） | Blender |
| `run_all.py` | 一键运行全部步骤并自动验收；`--check <模型.blend>` 验收你自己建的模型 | Python（会自动调用 Blender） |
| `silhouette.py` | 给任意模型补上两台参考相机，渲染剪影，统计对象数、顶点数、包围盒和文字对象数 | Blender |
| `verify.py` | 按 `expected.json` 逐项验收，输出 `out/verify_A.json` / `verify_B.json` | Python |
| `expected.json` | 验收标准：A 段是重建结果应与作者一致的数值，B 段是自己建模的及格线 | 被 `verify.py` 读取 |

所有输出都写进 `out/`（已在 `.gitignore` 中忽略）。脚本不会写 `prototype/` 以外的位置；读取 `../references/`，`--check` 时另外读取你指定的 `.blend`。

## 环境

- Blender 5.2（在 5.2.1 LTS 上测试）
- Python 3.10 及以上，带 `numpy`、`scipy`、`scikit-image`、`pillow`

```powershell
pip install numpy scipy scikit-image pillow
```

## 一次跑完

```powershell
python run_all.py
```

它会自动找 Blender：依次取 `--blender <路径>` 参数、环境变量 `BLENDER`、PATH 里的 `blender`，以及 Windows / macOS / Linux 的默认安装位置。然后依次跑完下面的步骤，最后按 `expected.json` 验收，逐项打印 `[OK]` / `[FAIL]`。

- **退出码：** 0 表示通过；1 表示未通过；2 表示缺 Blender 或缺 Python 库。
- **日志：** 每一步的完整输出在 `out/run_all.log`，版本信息在 `out/env.json`。

验收你自己建的模型（见 [09 篇](../docs/09_交给AI复现.md) 路线 B）：

```powershell
python run_all.py --check ..\my_build\T100_my.blend
```

### 手动逐步运行

在 `prototype/` 目录下运行。`$B` 换成你的 Blender 路径：

```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
python make_masks.py
python measure_blades.py
python tank_sdf.py 0.005
& $B -b --factory-startup --python proto_build.py
& $B -b out\T100_prototype.blend --python silhouette.py -- out\t
python compare.py out\t mine
python verify.py A out\t
```

`compare.py` 输出 IoU，应为：顶视机身区 0.742，侧视全图 0.716，侧视机身区 0.776。叠图在 `out\t_overlay.jpg`。`verify.py` 最后一行是 `VERIFY A PASS` 或 `FAIL`。

**读数时注意三点：**

- **顶视 R05 的“全图 IoU”只有约 0.40，这是正常的。** 参考图里的桨叶有透视和运动模糊，全图被桨叶拉低，所以不作为验收项；看大形用机身区 IoU。
- **对象数有两个口径。** `T100_prototype_stats.json` 的 741 是生成器建出的全部对象，含 14 个空物体（铰链、桨毂的父级）；`t_stats.json` 的 727 是 `silhouette.py` 只算参与渲染的几何体。两个数都对，验收各查各的。
- **包围盒随桨叶停放角度变。** 原型机是 3.13 × 3.00 × 1.00 m，比公开展开尺寸 3220 × 3224 × 975 mm 小一点，因为桨叶按 R05 的停放角度摆放，没有全部朝外伸直。

想看成品渲染：

```powershell
& $B -b out\T100_prototype.blend --python render_final.py -- out\final
```

## 注意

- `proto_build.py` 会**清空当前场景**再生成。请用 `--factory-startup` 在后台运行，不要在打开着其他工程的 Blender 里运行它。
- 渲染脚本优先用 OptiX，其次 CUDA / HIP / Metal，都没有时用 CPU（会慢很多）。
- 生成的 `.blend` 不含图片、字体和文字对象；模型上没有任何标志。
