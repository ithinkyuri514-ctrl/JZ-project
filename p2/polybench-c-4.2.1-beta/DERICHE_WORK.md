# Deriche 负责部分

> 下文保留最初的探索记录。[补充实验与报告章节](../../experiments/deriche/README.md)包括两种尺寸的手算和分段实测、容差依据、块宽预测与原始数据。

## 你要完成的内容

Deriche 的核心工作是找出递归滤波中的访存瓶颈，提出一种保持计算结果正确的优化，再用基线版本、输出比较和 Cachegrind 数据说明优化效果。作业报告里需要写清楚原循环为什么容易产生缓存未命中、你改了哪两段循环、正确性如何检查，以及性能数据和限制。

按 PDF 做正式实验时，每轮都应先写预测，再编辑代码，再跑正确性和 Cachegrind。报告至少记录基线和最终版本的 `D1mr`、`D1mw`、正确性结果，并解释变化。

## 这份代码里的热点

图像以 `img[i][j]` 的形式保存，`j` 方向连续。原实现的两个垂直递推以 `j` 为外层、`i` 为内层，因此相邻访问跨过整行，局部性较差。递推本身沿 `i` 有前后依赖，不能任意打乱同一列的计算顺序。

当前优化把若干相邻列作为一个 tile。每个 tile 保存各列自己的递推状态，正向递推仍按 `i` 递增，反向递推仍按 `i` 递减，内层则连续访问 tile 中相邻的 `j`。水平递推和每个像素的算术表达式保持原样。

## 早期的定性估算

Cache line 为 64 字节，默认像素类型是 4 字节 `float`，一条 line 可容纳 16 个像素。水平循环按连续像素访问，理想情况下每 16 个像素才需要从内存取一条新 line。Medium 数据集的 `H` 为 480，原垂直循环沿 `i` 访问时步长为 `480 × 4 = 1920` 字节，每次跳到另一条 line。D1 只有 32 KiB，720 行对应的活动行数已经超过它的 512 条 line 容量，因此预测原垂直循环会有较多 D1 miss。

分块后，内层遍历相邻的 `j`，每行会连续利用 line 中多个像素。预期 D1 miss 明显下降，同时递推方向不变，所以结果应与基线相同。以上是根据布局得到的定性预测，精确计数需要看 Cachegrind。

## 补算记录（2026-12-28）

### 计算范围与假设

只统计原版 [正向和反向列递推](deriche_base.c#L123-L148) 与 [分块版对应两段](medley/deriche/deriche.c#L132-L174)。每个方向都读一次图像 `imgOut`，正向写 `y1`，反向写 `y2`。按写分配和 LRU 估算，手算只计图像，实测包含分块状态。下表的单位为每幅图的 D1 缺失次数。

- Config A 的 D1 共 32 KiB，8 路，缓存行长 64 B。总行数为 32,768 ÷ 64 = 512，组数为 512 ÷ 8 = 64。
- 每个 `float` 占 4 B，一条缓存行容纳 64 ÷ 4 = 16 个值。`A[W][H]` 的第二维连续，沿第一维走一步跨过 H × 4 B。

### 32×32 的数据已在缓存中

每张图占 32 × 32 × 4 ÷ 64 = 64 条缓存行。四张图共 256 条，即 16 KiB，每组占 4 路，低于 8 路。进入纵向循环前，[横向结果合并](deriche_base.c#L118-L121)刚读过 `y1`、`y2` 并写过 `imgOut`。因此正反两遍各访问 1,024 个位置，预期图像的读、写缺失均为 0。128 列分块在这里实际只处理 32 列。

### 720×480 的原版与分块版

1. **原版。** 跨行步长为 480 × 4 = 1,920 B，即 30 条缓存行。固定一列，组号每步加 30，只轮转 64 ÷ gcd(64, 30) = 32 组。720 ÷ 32 = 22.5，单个数组每个被访问的组就需 22 或 23 条，超过 8 路。转到相邻列时原行已被逐出。每方向约有 720 × 480 = 345,600 次读缺失和同样多的写缺失。两方向合计 2 × 2 × 345,600 = **1,382,400 次**。
2. **128 列分块。** 每行分成 128、128、128、96 列，分别占 8、8、8、6 条缓存行。每个方向读、写各缺失 720 × 30 = 21,600 次。两方向合计 2 × 2 × 21,600 = **86,400 次**。

### 手算与小组联合复跑对照

| 尺寸与版本 | 手算读 / 写 | 实测读 / 写 | 手算总计 | 实测总计 | 实测减手算 |
|---|---:|---:|---:|---:|---:|
| 32×32 原版 | 0 / 0 | 0 / 0 | 0 | 0 | 0 |
| 32×32 分块 | 0 / 0 | 0 / 14 | 0 | 14 | +14 |
| 720×480 原版 | 691,200 / 691,200 | 691,200 / 691,200 | 1,382,400 | 1,382,400 | 0 |
| 720×480 分块 | 43,200 / 43,200 | 43,200 / 43,258 | 86,400 | 86,458 | +58 |

分块版初始化每列的历史数组时，小图正反两遍额外发生 8 + 6 = 14 次写缺失，大图为 25 + 33 = 58 次。大图纵向缺失实测降幅为 (1,382,400 − 86,458) ÷ 1,382,400 ≈ **93.75%**。完整内核还包括横向递推和结果合并，整核降幅为 **81.08%**。

本节为事后补算。可查 [分段计数表](../../experiments/deriche/counts.csv) 中的 `joint` 批次，以及 [原始数据、容差依据与新增块宽实验](../../experiments/deriche/README.md)。

## 文件

- `deriche_base.c` 是保留的 PolyBench 原始版本。
- `medley/deriche/deriche.c` 是优化版本，默认 tile 大小为 128，可用 `-DDERICHE_TILE=32` 等编译参数调整。
- `compare_deriche.py` 比较两份 PolyBench 输出。

## 复现正确性检查

在本目录执行以下命令。默认 PolyBench 输出只打印两位小数，因此这一步适合快速检查输出形状和明显错误。

```bash
gcc -O2 -I utilities -I medley/deriche utilities/polybench.c deriche_base.c \
  -DMEDIUM_DATASET -DPOLYBENCH_DUMP_ARRAYS -lm -o deriche_base_medium
gcc -O2 -I utilities -I medley/deriche utilities/polybench.c medley/deriche/deriche.c \
  -DMEDIUM_DATASET -DPOLYBENCH_DUMP_ARRAYS -lm -o deriche_opt_medium
./deriche_base_medium 2> out_base_medium.txt
./deriche_opt_medium 2> out_opt_medium.txt
python3 compare_deriche.py out_base_medium.txt out_opt_medium.txt
```

需要检查更高精度时，可复制源码和头文件到 `/tmp`，只改临时头文件中的打印格式。下面的 `%.9g` 会输出足够多的有效数字，项目源文件不受影响。

```bash
mkdir -p /tmp/deriche-check-base /tmp/deriche-check-opt
cp deriche_base.c /tmp/deriche-check-base/deriche.c
cp medley/deriche/deriche.c /tmp/deriche-check-opt/deriche.c
cp medley/deriche/deriche.h /tmp/deriche-check-base/deriche.h
cp medley/deriche/deriche.h /tmp/deriche-check-opt/deriche.h
sed -i 's/%0\.2f /%.9g /' /tmp/deriche-check-base/deriche.h /tmp/deriche-check-opt/deriche.h
gcc -O2 -fno-inline -I utilities -I /tmp/deriche-check-base utilities/polybench.c \
  /tmp/deriche-check-base/deriche.c -DMEDIUM_DATASET -DPOLYBENCH_DUMP_ARRAYS -lm \
  -o /tmp/deriche-check-base/run
gcc -O2 -fno-inline -I utilities -I /tmp/deriche-check-opt utilities/polybench.c \
  /tmp/deriche-check-opt/deriche.c -DMEDIUM_DATASET -DPOLYBENCH_DUMP_ARRAYS -lm \
  -o /tmp/deriche-check-opt/run
/tmp/deriche-check-base/run 2> /tmp/deriche-check-base/out.txt
/tmp/deriche-check-opt/run 2> /tmp/deriche-check-opt/out.txt
python3 compare_deriche.py /tmp/deriche-check-base/out.txt /tmp/deriche-check-opt/out.txt
```

## 复现性能检查

Cachegrind 运行时用 `-fno-inline` 方便在注释报告中定位 `kernel_deriche`。先编译两个 Medium 版本：

```bash
gcc -O2 -fno-inline -g -I utilities -I medley/deriche utilities/polybench.c deriche_base.c \
  -DMEDIUM_DATASET -lm -o deriche_base_cg
gcc -O2 -fno-inline -g -I utilities -I medley/deriche utilities/polybench.c medley/deriche/deriche.c \
  -DMEDIUM_DATASET -lm -o deriche_opt_cg
valgrind --tool=cachegrind --cache-sim=yes \
  --D1=32768,8,64 --LL=8388608,16,64 \
  --cachegrind-out-file=cachegrind.base ./deriche_base_cg
valgrind --tool=cachegrind --cache-sim=yes \
  --D1=32768,8,64 --LL=8388608,16,64 \
  --cachegrind-out-file=cachegrind.opt ./deriche_opt_cg
cg_annotate --auto=no --show=Dr,Dw,D1mr,D1mw,DLmr,DLmw cachegrind.base | grep kernel_deriche
cg_annotate --auto=no --show=Dr,Dw,D1mr,D1mw,DLmr,DLmw cachegrind.opt | grep kernel_deriche
```

本机一次测量中，`kernel_deriche` 的 D1 读写未命中数从 1,598,390 降至 302,416，约减少 81.1%。15 次交错运行的计时中位数为基线 7.473 ms、tile 32 为 6.363 ms、tile 128 为 5.824 ms。tile 128 相对基线约快 1.28 倍。这些时间来自当前机器和 Medium 数据集，提交报告时应标成实测结果，而非跨机器保证值。

## 测量限制

本机 Valgrind 3.18.1 虽然在 Cachegrind 文件头记录了命令行指定的 8 MiB LL，但运行日志同时提示发现了主机 L3，并用约 44 MB 的主机缓存参数做 LL 模拟。因此 LL 未命中数据不能直接当成 PDF 指定的 8 MiB 模拟结果。上面的 D1 参数仍按命令行设置。报告中应注明这个告警，并避免据此对 LL 未命中数下结论。

本次 Cachegrind 中，tile 128 的指令数高于基线，但 D1 未命中数明显下降。性能判断结合了 Cachegrind 和不带 Valgrind 的 PolyBench 计时，不应只用模拟器下的运行时间。

## 实验流程说明

这份优化代码是在探索过程中先改出来的，记录文档随后整理。因此文中的优化原因是对已测试方案的解释，不能冒充成代码修改之前写下的预测。后续若再改 tile 或循环，请先记录下面这几项，再开始修改。

```text
版本 / 日期
预测的 D1 读 miss 变化及原因
预测的 D1 写 miss 变化及原因
代码改动
输出比较结果
Cachegrind 的 D1mr / D1mw
结果解释
```
