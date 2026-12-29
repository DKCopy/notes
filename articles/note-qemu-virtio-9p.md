QEMU 的 virtio-9p 可以把宿主机上的一个目录提供给 Linux 客户机。配置时最容易混淆的是：宿主机用真实目录路径，客户机用 **mount tag** 找共享设备。

## 宿主机：只导出实验目录

以下是加入现有 QEMU 启动命令的参数片段。为示例单独准备一个目录，并用只读导出：

```sh
-virtfs local,path=/srv/vm-share,mount_tag=labshare,security_model=mapped-xattr,readonly
```

路径和标识不需要同名。不要用宿主机的用户目录或私密目录作为共享根；只读共享仍然允许客户机读取其中的文件。

## 客户机：用 tag 挂载

```sh
sudo mkdir -p /mnt/labshare
sudo mount -t 9p -o ro,trans=virtio,version=9p2000.L labshare /mnt/labshare
findmnt /mnt/labshare
```

挂载失败时分开查：客户机是否提供 9p 文件系统和 virtio transport、启动参数里的 tag 是否一致、共享路径是否可被 QEMU 进程读取。手工配置内核时可关注 `CONFIG_9P_FS`、`CONFIG_NET_9P`、`CONFIG_NET_9P_VIRTIO`，以及所选机器对应的 virtio 总线。

参考：[QEMU 启动参数文档](https://www.qemu.org/docs/master/system/invocation.html)。
