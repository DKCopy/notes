分析一个可稳定复现的 CPU 热点时，先记录整个负载的计数，再采样定位函数。计数和样本占比回答的是不同问题，不应直接互换。

## 先计数，再采样

```sh
perf list
perf stat -e cycles,instructions,cache-misses -- ./bench
perf record -o bench.perf.data -e cycles -g -- ./bench
perf report -i bench.perf.data
```

上面用 `cycles` 采样并记录调用栈。比较两个版本时，固定工作负载、CPU 绑定和构建方式，记录二进制、内核及 perf 版本；不要拿调试构建与优化构建的结果直接比较。硬件事件是否可用取决于本机 PMU、虚拟机配置与权限。

## 缺少符号或调用栈断裂

先确认报告加载了采样时的二进制和对应符号文件。若使用基于帧指针的回溯，应检查相关程序是否保留帧指针；必要时可试用 `--call-graph dwarf`，同时留意采样开销和采样文件大小。原笔记还记录了从内核源码树构建 perf 的做法；遇到依赖问题时，优先核对目标版本的 `tools/perf` 构建提示，不沿用另一版本的依赖清单。

参考：[perf-record(1)](https://man7.org/linux/man-pages/man1/perf-record.1.html)。
