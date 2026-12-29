virtio-net 启用多队列，只说明设备可以提供多个队列；收到的流量是否分散，还取决于实际使用的队列分流路径。

## 区分 RSS 和哈希上报

RSS 将流量映射到接收队列。把哈希值随数据交给客户机是另一项能力。QEMU 的 TAP 场景中，如果由 QEMU 本身收包，可以在 QEMU 侧分流；开启 vhost 数据路径时，则要看构建和运行环境是否支持 TAP 的 eBPF steering。QEMU 文档指出 eBPF RSS 路径不提供哈希上报，所以不能把客户机收不到哈希值直接等同于没有分流。

## 验证队列是否真的用起来

1. 记下 QEMU 版本、网卡设备属性、后端及 vhost 开关，不把不同后端的观察混在一起。
2. 在同一客户机先检查驱动队列配置，再对比单流和多条不同流下的接收队列统计。单条流长期落在一个队列并不异常。
3. 如果开关变化后流量仍只到一个队列，先查客户机和宿主机的队列配置是否匹配，再查 QEMU 是否装载 steering；确认之后再测性能。

不要把 TAP/vhost-net 的结论直接套用到 vhost-user。参考：[QEMU 的 virtio-net eBPF RSS 文档](https://www.qemu.org/docs/master/devel/ebpf_rss.html)。
