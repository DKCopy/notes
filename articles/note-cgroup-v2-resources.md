同一个服务被限速，可能是 CPU 配额用完，也可能是在等待内存回收。排查 cgroup v2 时，先确定控制器在哪一级生效，再读统计，最后才调整上限。

## 先定位进程和控制器

```sh
findmnt -t cgroup2
cat /proc/self/cgroup
cat /sys/fs/cgroup/cgroup.controllers
cat /sys/fs/cgroup/cgroup.subtree_control
```

`cgroup.controllers` 是当前层级可向子组启用的控制器，`cgroup.subtree_control` 则显示已为直接子组启用哪些控制器。在 systemd 管理的机器上，优先通过服务单元或委派后的子树设置限制，不直接改系统根层级。

## 区分绑定、配额和权重

- `cpuset.cpus.effective`：这个组真正可以使用的 CPU 集合。
- `cpu.max`：配额和周期。例子 `50000 100000` 表示每 100 ms 最多使用 50 ms 的累计 CPU 时间，约等于半个逻辑 CPU 的算力；它不把任务绑定到某颗核。
- `cpu.weight`：发生争用时的相对权重，不是固定上限。用 `cpu.stat` 中的 `nr_throttled` 和 `throttled_usec` 观察配额限制是否频繁发生。

## 区分内存压力和硬上限

`memory.high` 用于在越界时增加回收压力、节流；`memory.max` 是硬限制，回收不下来时可能触发该 cgroup 内的 OOM。查看 `memory.current`、`memory.events` 与 `memory.pressure`，不要只凭某次内存用量就认定是 OOM。排查磁盘限速时，`io.max` 按块设备的主次设备号设置，先把挂载点映射到正确的设备。

参考：[Linux 内核 cgroup v2 文档](https://docs.kernel.org/admin-guide/cgroup-v2.html)。
