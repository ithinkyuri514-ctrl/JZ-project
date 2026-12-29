# CS2202 P2 · 面向缓存的程序优化

本仓库收集图像旋转、平滑和 Deriche 滤波的实现与实验记录。[汇报稿](slides.pdf) 为 12 月 23 日的公开副本，第二页按成员代号列出分工。12 月 28 日补充了 [Rotate 逐行填充实验](p2/rotate-lab/padding/README.md)和 [Deriche 纵向手算与块宽实验](#deriche-工作入口)。最终报告和贡献声明待小组确认。

## 复现

在 Linux x86-64 或 WSL2 Ubuntu 24.04 下，准备 GCC/G++、binutils、Python 3.10+、taskset、Valgrind 3.22 和 valgrind/cachegrind.h。在仓库根目录运行下列命令。

```bash
bash tests/check.sh       # 联合正确性检查
bash experiments/run.sh   # 包含上述检查，并复现各模块的主要实验
```

计时进程默认绑定 CPU 0。若环境限制可用核心，可设 `CPU=2 bash experiments/run.sh` 等。每次全量复现写入新的 `experiments/replay.*` 目录，不覆盖已归档的数据。运行脚本会在 /tmp 下创建独立的编译目录。

| 内容 | 入口 | 关键对照 |
|---|---|---|
| Rotate 分块 | [实验记录](p2/rotate-lab/Rotate实验记录.md) · [手算和预测](p2/rotate-lab/predictions.md) · [分块实现](p2/rotate-lab/tiles.h) | 原始循环、固定块、自适应 A/B |
| Rotate 逐行填充 | [实验记录](p2/rotate-lab/padding/README.md) · [预测](p2/rotate-lab/padding/predictions.md) · [源码](p2/rotate-lab/padding/padding.c) | 在相同 32×32 块上改变目标行距，分开比较核心和含复制的完整调用 |
| Smooth | [实现](p2/smooth-lab/kernels.c) · [原始汇总](p2/smooth-lab/P2_Comparison_Results.txt) · [10 份原始 profile](p2/smooth-lab/profiles.tar.gz) | 原始 AoS、行指针 AoS、分通道 SoA |
| Deriche | [工作入口](#deriche-工作入口) · [实验记录](experiments/deriche/README.md) · [块宽预测](experiments/deriche/predictions.md) | 原始列遍历、默认 128 列分块及 8 / 16 列对照 |

### 如何检查最终接口

[联合入口](src/rotate.c) 使用自适应 Rotate A 和 Smooth 行指针版。两个填充版本、固定 16×32、SoA 和原始循环均注册为对照。课程提供的 `p2/perflab-handout/kernels.c` 保持原样，单独编译该目录不会运行联合实现。

[检查脚本](tests/check.sh) 只在编译 Smooth 对象时重命名其中两个 Rotate 占位符，链接实际 Rotate 实现和课程 Driver。使用 64 位构建，临时启用 clock.c 的 x86-64 分支，保留原始正确性检查。原 Driver 的指针对齐代码有 64 位编译警告。-t 跳过模板中的示例队名。另测 Smooth 的 16 个尺寸。

## Deriche 工作入口

Deriche 使用 PolyBench 的 `kernel_deriche`。原版逐列扫描，分块版同时处理相邻列，每列独立保存递推状态，保持正向和反向的计算顺序。本次补充了两种尺寸的缓存缺失手算、分段实测、浮点容差说明和块宽对照实验。

| 要查看的内容 | 文件与说明 |
|---|---|
| 优化实现 | 对照[原版纵向循环](p2/polybench-c-4.2.1-beta/deriche_base.c#L123-L148)和[分块版纵向循环](p2/polybench-c-4.2.1-beta/medley/deriche/deriche.c#L132-L174)。默认每块 128 列，可通过 `DERICHE_TILE` 调整。 |
| 手算与预测 | [原实验笔记与补算](p2/polybench-c-4.2.1-beta/DERICHE_WORK.md)解释 32×32 和 720×480 的缓存行为。[新增实验的事前预测](experiments/deriche/predictions.md)比较 8、16、128 列。 |
| 正确性 | [输出比较脚本](p2/polybench-c-4.2.1-beta/compare_deriche.py)逐项比较 9 位有效数字的输出，采用[相对容差 1e-5 和绝对容差 1e-6](experiments/deriche/README.md#正确性与容差)。[六种尺寸的检查结果](experiments/deriche/native.txt)覆盖单行、单列和非整块尾部。 |
| 缓存数据 | [分段计数表](experiments/deriche/counts.csv)中，`joint` 对应[联合复跑](experiments/raw-20261228.tar.gz)，`sweep` 对应[新增块宽实验](experiments/deriche/profiles.tar.gz)。`vertical` 为正反两段合计，`kernel` 为完整内核。 |
| 计时与分析 | [实验记录](experiments/deriche/README.md)分开报告 Cachegrind 缺失次数与原生耗时。Mac [第一批](experiments/deriche/first-run/times.csv)和[第二批](experiments/deriche/times.csv)均保留全部样本。 |

**联合复跑结果**　720×480 下，128 列分块使纵向 D1 缺失从 1,382,400 次降到 86,458 次，减少 93.75%。完整内核的 D1 缺失减少 81.08%，计时加速 1.12×。32×32 下，原版纵向数据已在缓存中，分块初始化额外产生了 14 次写缺失。

### 单独复现 Deriche

在仓库根目录按需运行。联合脚本比较原版与默认 128 列版，下方两个独立实验脚本还会测试 8 和 16 列。

```bash
python3 tests/test_deriche.py          # 仅需 Python 3.10+，核对归档计数和比较器
python3 experiments/deriche/native.py  # 需要 C 编译器，逐项检查并计时 20 轮
sh experiments/deriche/profile.sh      # Linux x86-64，需 GCC 和 Valgrind，采集 Config A
```

两个实验脚本会打印新的临时输出目录。要从新归档生成分段计数表，将 `profile.sh` 打印的 `Archive` 路径传给 [extract.py](experiments/deriche/extract.py)。不传路径时，脚本读取仓库中的两份归档。

## 读数时注意

[联合复跑数据](experiments/results.csv) 和[复跑说明](experiments/README.md) 记录本次复现。原实验各自保存在 p2 下。数据来源和采样范围不同，不能将不同批次的基线和优化值混算。

- Rotate 汇报第 3 页的 5.10× 对应首轮固定 16×32。自适应 A 在该布局选 24×32，含查表为 4.81×。逐行填充显著减少部分尺寸的冲突，恢复紧凑输出也会产生额外开销。
- Smooth 汇报采用 512² 运行 10 次的全进程缓存计数和 2048² 运行 100 次的两轮计时。SoA 包含临时分配与转换。独立 README 中的 1 次运行仅为示例。
- Deriche 原记录的 Medium 数据为 D1 下降 81.1%、15 轮计时加速 1.28×，汇报为 D1 下降 79.9%、21 轮加速 1.29×。这两批与本次联合复跑分别保留，最终报告应明确所用批次。

## 来源及提交前事项

Rotate 来自组内分块与填充实验目录。Smooth 原始源码、测试、对照表和完整 Cachegrind 记录取自 Smooth 负责成员提供的 P2_Smooth_Complete.zip，未收录预编译程序。Deriche 沿用小组已有的原版和 128 列分块实现，本次新增的分析、验证脚本与数据见 [Deriche 工作入口](#deriche-工作入口)。导入材料的提交人不代表各模块作者。编写、整理和核验过程使用了 AI 辅助，个人贡献及关键提示词由小组据实记录。

- [ ] 完成 report.pdf，按课程要求列出首页贡献、各章作者、实际进度和关键决策、5–10 条真实提示词与验证过程、正文和可复查的数据来源。
- [x] 补齐 [Deriche 两种尺寸的纵向手算与实测对照、容差理由](experiments/deriche/README.md)和[新增块宽实验的事前预测](experiments/deriche/predictions.md)，保留探索结果与异常样本。
- [ ] 核实各项早期预测的原始依据。Deriche 最初的 128 列实现仅有事后整理记录，若无更早材料，按探索实验披露。
- [ ] 核定参考计时平台与报告主数据，更新汇报稿并检查最终提交目录。个人学号和签名只放在课程指定的提交渠道。
