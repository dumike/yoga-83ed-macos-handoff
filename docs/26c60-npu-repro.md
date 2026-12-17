# Yoga 83ED 上的 Hexagon 计算精度复现

第一台 83ED 的独立测试，尚未向上游提交新 Issue。[结构化结果](../evidence/26c60-trial.json)。依据 [b7eb8dd](https://github.com/sqlsec/Snapdragon-Hackintosh/tree/b7eb8dd7dd46efda09a0c7af4ad4fec116ba17b6)。

## 环境和复现

- Yoga 83ED，26C60，Darwin 和 KPI 均为 27.3.0。使用 00075 CDSP 固件，Hexagon v73，8 MiB VTCM。保留本机无线、面板和图形改动。与上游的 CDSP 源码目录逐文件相同，原版与合并版编出的 DSP 模块、实机所用模块 SHA-256 均为 `869a65f3c959d52ec749bad3183e767414644b138907b89b7f5544719e5fb7ed`。
- 按仓库 [build.sh](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd/tools/cdsp-npu/build.sh) 构建。Linux 使用 Ubuntu Clang/LLD 21.1.8，Mac 使用 Xcode 27.1。单独把 [x1e_npu_bench.c](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd/tools/cdsp-npu/x1e_npu_bench.c) 以 arm64、-O2 链接同版 libcdsprpc。未安装替代系统服务。
- CDSP 已就绪后，普通用户连续三轮运行 `./x1e_npu_bench --no-leak-test`。每轮 1,000 次 ECHO 正常、500 次 HMX 压测无调用失败，每次程序退出码都是 0。检查下列数值可复现精度问题。

| 测试 | 三轮共同结果 |
|---|---|
| HMX_GEMM_W8A8_VERIFY 64×32×32 | 最大绝对误差 0.799629，首个元素 −0.6147，对照 −0.0550 |
| HMX_GEMM_W8A8_1024 | 采样误差 0.098000 |
| PACK_Q4_F16 1024×2048 | 逐元素最大误差 0.770020 |
| FP16 64×1024×2048，转置权重 | 相对直接 Q4 路径抽查八点，最大差值 0.228632 |
| HMX_GEMM_FP16_PREPACK 1024³ | 最大误差 0.000002 |
| 六层 CNN 和八层 VTCM 图 | 最大误差 0.000005 和第一行误差 0.000384 |

## 代码依据和建议

- [W8A8 检查](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd/tools/cdsp-npu/x1e_npu_bench.c#L541-L581) 仅打印前四个大于 0.05 的误差。建议另计全部超差项，并在验算失败时返回非零。可将 [量化、零点和移位](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd/tools/cdsp-npu/npu_graph.h#L285-L367) 的标量对照与 HMX 输出按阶段比对，先定位首次偏离的位置。
- [Q4 对照](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd/tools/cdsp-npu/x1e_npu_bench.c#L343-L400) 逐元素比较了打包结果，但后续仅对 M=64 的八个点做比较。M=1 输出的零来自初始值。建议分别保存两组参照并核查 [HVX 成对打包](https://github.com/sqlsec/Snapdragon-Hackintosh/blob/b7eb8dd/tools/cdsp-npu/npu_skel.c#L1037-L1074) 后首个不一致位置的通道、索引与预期值。
- 以上是可复现的输出差异和排查建议。没有确定底层根因，未验证实况文本是否经过这些算子。
