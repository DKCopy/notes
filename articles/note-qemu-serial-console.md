在 QEMU 里，**宿主机字符后端、客户机内核控制台和登录提示**是三件事。能看到启动日志，说明输出路径通了；看不到登录提示，不一定是 QEMU 串口坏了。

## 本机终端：显式选择 stdio

把下面的片段加到 x86_64 QEMU 启动命令中。这里明确禁用图形显示和 HMP monitor，避免 monitor 和串口竞争终端：

```text
-display none -monitor none -serial stdio
```

不要再叠加会把串口和 monitor 复用到终端的 `-nographic` 默认用法。若使用 `-kernel` 直接启动 Linux，把 `console=ttyS0,115200` 加入已有的 `-append` 参数；从磁盘引导则在客户机引导器中调整内核参数，保留原有的根文件系统设置。

## 独立客户端：改用 Unix socket

下面这一组与上面的 stdio 后端二选一。先创建仅当前用户可访问的宿主机目录，将示例路径替换为该目录中的 socket 路径。

```text
-display none -monitor none
-chardev socket,id=ser0,path=/path/to/private-dir/serial.sock,server=on,wait=off
-serial chardev:ser0
```

`server=on` 表示 QEMU 监听，`wait=off` 表示不等待客户端就启动虚拟机。需要捕捉早期输出时，应尽早连接。Unix socket 不需要开放 TCP/Telnet 监听端口。

## 有日志但没有登录提示

先确认当前机器的串口设备确实是 `ttyS0`。如果客户机使用 systemd，检查 `serial-getty@ttyS0.service`；系统可能已根据控制台设置自动启动它。原笔记用了 `getty@ttyS1.service`，既混淆了服务模板，设备也要以客户机实际串口为准。

## 验证范围

用 QEMU **8.1.1** 的 TCG 模式和 Linux **6.12.33** 做了两次无网络启动。客户机在 `ttyS0` 输出固定标记，宿主机分别从 stdio 和 Unix socket 收到。**验证的是启动输出链路，不包括完整登录流程、Telnet 或 libvirt 配置。** 登录服务的模板名称另与 systemd 文档核对。

参考：[QEMU 启动参数](https://www.qemu.org/docs/master/system/invocation.html) · [systemd-getty-generator](https://www.freedesktop.org/software/systemd/man/latest/systemd-getty-generator.html)。
