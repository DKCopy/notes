initramfs 排障最省事的起点是检查**实际启动的那份镜像**，而不是立即重建和覆盖它。内核版本、镜像名称和引导项有可能并不一一对应。

## 先检查镜像里有什么

在采用对应镜像命名方式的发行版上，可以这样读取镜像与其中的文件：

```sh
image="/boot/initramfs-$(uname -r).img"
lsinitrd "$image"
lsinitrd -m "$image"
lsinitrd -f /etc/ld.so.conf "$image"
```

`lsinitrd -m` 面向指定镜像；`dracut --list-modules` 列出本机 dracut 可用的模块，含义不同。检查存储故障时，还要把 dracut 模块、内核驱动和内核命令行三个层次分开。

## 重建和启动排障

`--hostonly` 生成与当时机器环境关联更紧的镜像。更换根盘的连接方式或迁移机器前，保留可启动的旧项或通用恢复镜像，别把唯一的启动项覆盖掉。

遇到早期启动故障，可以在临时引导项上用 `rd.debug` 增加日志，或用 `rd.break=pre-mount` 在挂载前停下来检查。记录根分区能否识别、所需驱动是否进入镜像，再决定是改镜像还是改引导参数。

参考本机 `man dracut`、`man dracut.cmdline` 和 `man lsinitrd`；命令选项与默认策略以发行版提供的版本为准。
