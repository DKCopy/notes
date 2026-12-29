验证 QinQ 时，先回答一个简单问题：**双层 VLAN 标签是否真的在报文字节里？** 再去查驱动是否识别、剥离或插入这些标签。QinQ 报文能被转发，不代表硬件卸载已生效；反过来，开启剥离后在接收缓冲区看不到标签，也不代表线上报文没带标签。

## 构造三个对照样本

实验只使用本地 PCAP 文件，不绑定网卡，也不向网络发包。下面生成无标签、单标签和双标签三种帧，MAC 地址和 VLAN ID 都是示例值。双标签样本外层 TPID 为 `0x88a8`、VID 100，内层 TPID 为 `0x8100`、VID 200。

```python
from struct import pack

mac = bytes.fromhex("020000000002020000000001")
cases = [(), (0x8100, 200), (0x88a8, 100, 0x8100, 200)]
with open("in.pcap", "wb") as f:
    f.write(pack("<IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1))
    for index, tags in enumerate(cases, start=1):
        header = mac + pack("!" + "H" * (len(tags) + 1), *tags, 0x88b5)
        frame = header.ljust(60, b"\0")
        f.write(pack("<IIII", index, 0, len(frame), len(frame)))
        f.write(frame)
```

## 用 testpmd 建立不卸载的基线

实测版本为 **DPDK 23.11.0**。下面的 `0,1` 是本次使用的逻辑 CPU，其他机器可换成两个允许使用的逻辑 CPU。输出文件会被 PCAP PMD 覆盖，应使用专用实验目录。

```sh
dpdk-testpmd -l 0,1 --no-pci --no-huge --no-shconf --no-telemetry -m 256 \
  --vdev='net_pcap0,rx_pcap=in.pcap,tx_pcap=out.pcap' -- \
  -i --no-numa --nb-cores=1 --total-num-mbufs=2048 \
  --port-topology=chained --no-flush-rx --forward-mode=io
```

在 testpmd 中输入 `start`，待样本读完后输入 `stop` 和 `quit`。用 `tcpdump -eenr out.pcap` 核对标签，再逐帧比较输入和输出的以太网数据；**不直接比较两个 PCAP 文件**，因为时间戳和文件头可能不同。

| 对照 | 已观察结果 |
| --- | --- |
| 保留 `--no-flush-rx` | RX 3 / TX 3；三帧的以太网字节与输入完全相同 |
| 去掉 `--no-flush-rx` | RX 0 / TX 0；短 PCAP 样本被启动时的 RX 清空步骤吃掉，不能据此判断 VLAN 丢包 |

## 回到实卡时，先核对能力和标志位

原笔记列的是多种网卡和驱动的行为，不能拼成一组通用开关。先在对应端口查看 `show port 0 rx_offload capabilities`，再独立验证 **filter、strip、TPID 配置和 TX insert**。这些配置的作用不同，命令存在不等于设备支持。

如果驱动设置了 `RTE_MBUF_F_RX_QINQ_STRIPPED`，按 23.11 的 mbuf 定义，外层已删除，其 TCI 在 `vlan_tci_outer`；若同时有 `RTE_MBUF_F_RX_VLAN_STRIPPED`，才表示两层都已剥离，内层 TCI 在 `vlan_tci`。所以应一起看线上帧、mbuf 字节和 `ol_flags`，不要只看一个抓包位置。

**验证边界：** 本次只验证文件输入、软件转发和输出的 VLAN 字节保留，以及 RX 清空对短样本的影响。没有验证 IGB、I40E、IXGBE、NGBE、TXGBE 或 mlx5 的硬件 QinQ offload，不发布原稿中的跨网卡结论。

参考：[DPDK 23.11 PCAP PMD](https://doc.dpdk.org/guides-23.11/nics/pcap_ring.html) · [testpmd 命令](https://doc.dpdk.org/guides-23.11/testpmd_app_ug/testpmd_funcs.html) · [mbuf 标志位定义](https://doc.dpdk.org/api-23.11/rte__mbuf__core_8h.html)。
