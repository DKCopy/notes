memif 将控制面和数据面分开：Unix socket 用于建立连接，共享内存用来交换数据包。排障时先确认接口已连接，再看有没有包，不要一开始就看吞吐。

## 固定一对端点

在两端的 DPDK EAL 参数中显式写清角色、接口 ID 和 socket。例如这两个是各自命令的参数片段，不是完整启动命令：

```text
--vdev=net_memif0,role=server,id=0,socket=/tmp/lab-memif.sock
--vdev=net_memif0,role=client,id=0,socket=/tmp/lab-memif.sock
```

客户端与服务器需访问同一个 socket，接口 ID 要配对；双进程独立启动时还应分别配置 EAL 资源，避免争用同一个文件前缀或 CPU。原实验采用单收发队列，先用少量连通性流量追踪每一段。

## 按路径检查计数器

先检查 socket 和端口连接状态，再分别观察物理口、客户端 memif 口和服务端 memif 口的收发统计。做应答测试时，两边反向计数也应增加；如果 memif 收包却没有回包，先查转发模式和端口绑定。某一跳显示校验和状态未知，与校验和被判坏不是一回事，应结合具体端口的卸载配置分析。

用连接性结果定位路径后，才适合增加队列、调整环大小或跑吞吐对照。参考：[DPDK Memif PMD](https://doc.dpdk.org/guides/nics/memif.html)。
