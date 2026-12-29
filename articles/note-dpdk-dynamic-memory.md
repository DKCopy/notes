DPDK 23.11 的动态内存模式下，`--socket-limit` **不会禁止所有动态分配**。它限制的是对应 NUMA 节点上的 DPDK 大页内存增长，而不是直接给每次 `rte_malloc()` 的申请字节数设上限。原笔记把这两件事混在了一起。

## 先区分三个量

- **预留的大页池**：操作系统可供 DPDK 取用的页数，不等于某个进程当前已经使用的页数。
- **启动预分配**：`-m` 或 `--socket-mem` 可以在初始化时预分配内存。按 DPDK 23.11 文档，这些预分配的大页不会随普通释放操作归还给系统；动态增长得到的大页可以在条件满足时归还。
- **动态增长上限**：23.11 的 `--socket-limit` 按节点设置，某个节点填 `0` 表示不为该节点启用这个限制。上限不是进程 RSS，也不是应用请求字节数之和。

另外，动态模式下跨页的 IOVA 连续性没有默认保证。有明确要求的分配应该显式使用相应的 memzone 约束，并处理分配失败。

## 两组对照实验

环境：DPDK **23.11.0**，Linux **6.12.33**，QEMU **8.1.1** 虚拟机，单 NUMA 节点，预留 64 个 **2 MiB** 大页，无网卡访问。各从新启动的进程测试，在节点 0 连续调用两次 `rte_malloc_socket()`，每次请求 **12 MiB**，最后释放成功分配的内存。

```sh
./probe -l 0 --no-pci --in-memory --no-telemetry --socket-limit=20
./probe -l 0 --no-pci --in-memory --no-telemetry --socket-limit=32
```

| 上限 | 第一次 | 第二次 | 空闲大页：EAL 初始化后 → 第一块后 → 第二块后 → 释放后 |
| --- | --- | --- | --- |
| 20 MiB | 成功 | 失败 | 63 → 56 → 56 → 63 |
| 32 MiB | 成功 | 成功 | 63 → 56 → 49 → 63 |

每次成功申请 **12 MiB**，实测空闲大页减少 **7 页（14 MiB）**，不是按请求值直接扣 12 MiB。对照组改变的只有上限；在本实验里，上限为 20 MiB 时仍可完成第一次分配，但不能继续增长完成第二次。释放后两个进程在退出前都恢复到各自的初始化后基线。

## 最小探针

下面是用于重现观察的精简版。在有相应版本开发包、已配置大页的隔离实验机上编译。探针申请和释放 DPDK 内存，读取的是当前节点的空闲大页计数；不修改系统的大页配置。

```c
#include <stdio.h>
#include <rte_eal.h>
#include <rte_lcore.h>
#include <rte_malloc.h>

static int free_pages(unsigned node)
{
    char path[192];
    int pages = -1;
    snprintf(path, sizeof(path),
        "/sys/devices/system/node/node%u/hugepages/hugepages-2048kB/free_hugepages",
        node);
    FILE *f = fopen(path, "r");
    if (f) {
        if (fscanf(f, "%d", &pages) != 1)
            pages = -1;
        fclose(f);
    }
    return pages;
}

int main(int argc, char **argv)
{
    if (rte_eal_init(argc, argv) < 0)
        return 1;

    unsigned node = rte_socket_id();
    const size_t bytes = 12u * 1024 * 1024;
    int baseline = free_pages(node);
    void *a = rte_malloc_socket("first", bytes, 0, node);
    int first = free_pages(node);
    void *b = rte_malloc_socket("second", bytes, 0, node);
    int second = free_pages(node);
    printf("first=%s second=%s pages=%d,%d,%d\n",
           a ? "OK" : "FAIL", b ? "OK" : "FAIL",
           baseline, first, second);

    rte_free(b);
    rte_free(a);
    printf("after_free=%d\n", free_pages(node));
    return rte_eal_cleanup() < 0;
}
```

```sh
cc -Wall -Wextra probe.c -o probe $(pkg-config --cflags --libs libdpdk)
```

`free_hugepages` 统计整个节点的页池，不是进程专属计数；只有在实验期间没有其他负载竞争这个页池时，才能直接做上述对照。本实验没有验证多 NUMA、真实网卡 DMA、预分配路径或其他 DPDK 版本。新版文档使用 `--numa-mem` / `--numa-limit`，实际参数以安装版本为准。

参考：[DPDK 23.11 EAL 内存模型](https://doc.dpdk.org/guides-23.11/prog_guide/env_abstraction_layer.html) · [23.11 Linux EAL 参数](https://doc.dpdk.org/guides-23.11/linux_gsg/linux_eal_parameters.html) · [新版 EAL 参数](https://doc.dpdk.org/guides/linux_gsg/linux_eal_parameters.html)。
