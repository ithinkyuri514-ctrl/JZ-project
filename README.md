# CS2202 P2 · 面向缓存的程序优化

本仓库收集图像旋转、平滑和 Deriche 滤波的实现与实验记录。[汇报稿](slides.pdf) 为 12 月 23 日的公开副本，第二页按成员代号列出分工。12 月 28 日新增的 Rotate 逐行填充实验见[补充记录](p2/rotate-lab/padding/README.md)。最终报告和贡献声明待小组确认。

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
| Deriche | [原版](p2/polybench-c-4.2.1-beta/deriche_base.c) · [分块版](p2/polybench-c-4.2.1-beta/medley/deriche/deriche.c) · [原记录](p2/polybench-c-4.2.1-beta/DERICHE_WORK.md) · [手算、实测与复现](experiments/deriche/README.md) | 原始列遍历、默认 128 列分块及 8 / 16 列对照 |

### 如何检查最终接口

[联合入口](src/rotate.c) 使用自适应 Rotate A 和 Smooth 行指针版。两个填充版本、固定 16×32、SoA 和原始循环均注册为对照。课程提供的 `p2/perflab-handout/kernels.c` 保持原样，单独编译该目录不会运行联合实现。

[检查脚本](tests/check.sh) 只在编译 Smooth 对象时重命名其中两个 Rotate 占位符，链接实际 Rotate 实现和课程 Driver。使用 64 位构建，临时启用 clock.c 的 x86-64 分支，保留原始正确性检查。原 Driver 的指针对齐代码有 64 位编译警告。-t 跳过模板中的示例队名。另测 Smooth 的 16 个尺寸。

Deriche 在 32×32 和 720×480 下以 9 位有效数字输出 float。比较脚本用 1e-5 相对容差和 1e-6 绝对容差，检查脚本同时核实输出数量。[容差依据及边界检查](experiments/deriche/README.md#正确性与容差)列出逐项判据、错误计数和最大误差。

## 读数时注意

[联合复跑数据](experiments/results.csv) 和[复跑说明](experiments/README.md) 记录本次复现。原实验各自保存在 p2 下。数据来源和采样范围不同，不能将不同批次的基线和优化值混算。

- Rotate 汇报第 3 页的 5.10× 对应首轮固定 16×32。自适应 A 在该布局选 24×32，含查表为 4.81×。逐行填充显著减少部分尺寸的冲突，恢复紧凑输出也会产生额外开销。
- Smooth 汇报采用 512² 运行 10 次的全进程缓存计数和 2048² 运行 100 次的两轮计时。SoA 包含临时分配与转换。独立 README 中的 1 次运行仅为示例。
- Deriche 原记录的 Medium 数据为 D1 下降 81.1%、15 轮计时加速 1.28×，汇报为 D1 下降 79.9%、21 轮加速 1.29×。这两批与本次联合复跑分别保留，最终报告应明确所用批次。

## 来源及提交前事项

Rotate 来自组内分块与填充实验目录。Smooth 原始源码、测试、对照表和完整 Cachegrind 记录取自 Smooth 负责成员提供的 P2_Smooth_Complete.zip，未收录预编译程序。Deriche 沿用小组仓库已有实现。导入材料的提交人不代表各模块作者。编写、整理和核验过程使用了 AI 辅助，个人贡献及关键提示词由小组据实记录。

- [ ] 完成 report.pdf，按课程要求列出首页贡献、各章作者、实际进度和关键决策、5–10 条真实提示词与验证过程、正文和可复查的数据来源。
- [x] 补齐 [Deriche 两种尺寸的纵向手算与实测对照、容差理由](experiments/deriche/README.md)和[新增块宽实验的事前预测](experiments/deriche/predictions.md)，保留探索结果与异常样本。
- [ ] 核实各项早期预测的原始依据。Deriche 最初的 128 列实现仅有事后整理记录，若无更早材料，按探索实验披露。
- [ ] 核定参考计时平台与报告主数据，更新汇报稿并检查最终提交目录。个人学号和签名只放在课程指定的提交渠道。
