# build-inputs —— 编译原料

这里放**不是我们自己编出来的**、但打包 boot 镜像需要的输入。二进制不入库，
从 [Releases v1.0.0](https://github.com/superfreazy/whyred-linux/releases/tag/v1.0.0) 下载：

```bash
curl -fL -o build-inputs/initramfs-7.0.14-sdm660.cpio.zst \
  https://github.com/superfreazy/whyred-linux/releases/download/v1.0.0/initramfs-7.0.14-sdm660.cpio.zst
md5sum -c <<'EOF'
0e3549949859a16f1f94539108bb4597  build-inputs/initramfs-7.0.14-sdm660.cpio.zst
EOF
```

## 清单

| 文件 | 是什么 | 什么时候用 |
|---|---|---|
| `initramfs-7.0.14-sdm660.cpio.zst` | boot 镜像里的 ramdisk 原文（zstd cpio，26 个模块，`.BTF` 已剥） | 只在**精确重建** boot 镜像时需要（`scripts/build/pack-boot-img.py --initramfs`） |
| （你自己的）原厂 boot.img | 提供 boot header（cmdline / 地址 / `page_size=4096`） | 打包时作 `--template`。**用你自己机器的 dump**，不要用别人的 |

## 关于原厂 boot.img

`pack-boot-img.py` 需要一个模板来继承 header 字段，以及你自己机器的
`pmos_boot_uuid` / `pmos_root_uuid`。请在设备上先 dump：

```bash
sudo dd if=/dev/mmcblk1p58 of=/tmp/boot-stock.img bs=4M status=progress
```

这份文件**设备相关**（cmdline 里是那台机器的 UUID），不要跨机器使用，也不要提交到仓库。
如果你只是想刷本项目的成品镜像，用 `scripts/flash/set-cmdline.py` 改 UUID 即可，不需要这个模板。

## 不需要放这里的东西

- 内核源码（249 MB）：从上游 tag 下载，见 [`../config/kernel/README.md`](../config/kernel/README.md)。
- 内核 config / 补丁：已经在 `config/kernel/`。
- 最终 boot 镜像 / 模块：在 `releases/`。
