# 产物校验和

> 二进制不进 Git 仓库，作为 **GitHub Releases** 资产分发（与 `virgo-linux` / `A688T-Linux` 一致）。
> 下载后放进 `releases/`（原料放 `build-inputs/`），本文档与脚本里的路径即可直接使用。
> **刷机前必须核对这些值。**

- Release：<https://github.com/superfreazy/whyred-linux/releases/tag/v1.0.0>
- 版本：`v1.0.0`（对应内核 `7.0.14-sdm660` + Landlock + DTB 4.082 V）

## 1. 刷机产物（放 `releases/`）

| 资产 | 大小 (B) | md5 | sha256 |
|---|---|---|---|
| `boot-7.0.14-sdm660-landlock.img` | 25,604,096 | `bb539434ec8239d9f15f6c91b92adde9` | `145dcad7bc72fae4a106f4ddcddc594a2559eb5fc56fb16430ada52486fb2830` |
| `modules-7.0.14-sdm660-nobtf.tar.gz` | 11,781,574 | `fb46b7e6fe5475707597b5601d54a331` | `25f24bc87595904d65952b4c65dfdea7b54d7529df7a3abd9eaac40cb2160c9f` |
| `qcom_smbx-7.0.14-sdm660-v2.ko.zst` | 113,097 | `9df73f41b451ddaf93165483b6ea35ea` | `bb0819afbc511a2ccbf08a32ffc2811b5a400667e9d822d11494a2f7bda9a913` |

| 资产 | 用途 |
|---|---|
| `boot-…-landlock.img` | **要刷的 boot 分区镜像**：内核 + DTB + initramfs 全在里面 |
| `modules-…-nobtf.tar.gz` | 641 个 rootfs 模块，`.BTF` 已剥净；刷 boot 前必须先换掉 |
| `qcom_smbx-…-v2.ko.zst` | 充电限流模块单文件。**可选**——上面两个文件里都已包含它，只有"单独更新这一个模块"时才需要，装法见 [`docs/09`](../docs/09-charge-limit.md) §3 |

## 2. 编译原料（放 `build-inputs/`）

| 资产 | 大小 (B) | md5 | sha256 |
|---|---|---|---|
| `initramfs-7.0.14-sdm660.cpio.zst` | 12,649,023 | `0e3549949859a16f1f94539108bb4597` | `86b86cbe54c41206db68f734ac0c0f2c40cf12459032430b5f908b0519dea2b2` |

这是 boot 镜像里的 ramdisk 原文。只有按 [`docs/04`](../docs/04-build-from-source.md) 精确重建镜像时才需要；
正常刷机不用下载。

## 3. 下载与校验

```bash
REPO=/path/to/whyred-linux
cd "$REPO"
BASE=https://github.com/superfreazy/whyred-linux/releases/download/v1.0.0

curl -fL -o releases/boot-7.0.14-sdm660-landlock.img        $BASE/boot-7.0.14-sdm660-landlock.img
curl -fL -o releases/modules-7.0.14-sdm660-nobtf.tar.gz     $BASE/modules-7.0.14-sdm660-nobtf.tar.gz
curl -fL -o releases/qcom_smbx-7.0.14-sdm660-v2.ko.zst      $BASE/qcom_smbx-7.0.14-sdm660-v2.ko.zst
curl -fL -o build-inputs/initramfs-7.0.14-sdm660.cpio.zst   $BASE/initramfs-7.0.14-sdm660.cpio.zst
```

校验（不通过就不要刷）：

```bash
md5sum -c <<'EOF'
bb539434ec8239d9f15f6c91b92adde9  releases/boot-7.0.14-sdm660-landlock.img
fb46b7e6fe5475707597b5601d54a331  releases/modules-7.0.14-sdm660-nobtf.tar.gz
9df73f41b451ddaf93165483b6ea35ea  releases/qcom_smbx-7.0.14-sdm660-v2.ko.zst
0e3549949859a16f1f94539108bb4597  build-inputs/initramfs-7.0.14-sdm660.cpio.zst
EOF
```

## 4. 镜像内部指标（可独立复核）

```
page_size      = 4096
kernel 字段    = 12,945,480 B = gzip(Image 32,483,840 B) + DTB 57,249 B
ramdisk 字段   = 12,649,023 B (zstd cpio)
DTB            = Xiaomi Redmi Note 5 Pro, voltage-max-design-microvolt = 4,082,304 µV
initramfs      = 26 个模块，带 .BTF 的 0 个
kernel banner  = Linux version 7.0.14-sdm660 (Ubuntu clang 23.1.6, LLD 23.1.6)
```

```bash
python3 scripts/verify/verify-boot-img.py releases/boot-7.0.14-sdm660-landlock.img \
  --expect-version 7.0.14-sdm660 --expect-voltage 4082304
# 末行应为 RESULT : PASS
```

## 5. 自己编的产物

按 [`docs/04`](../docs/04-build-from-source.md) 编出来的东西，请以这三项为对账基准：

| 中间产物 | 大小 (B) | md5 |
|---|---|---|
| `arch/arm64/boot/Image` | 32,483,840 | `9ba5333d715b8d570f0cab9a2d386122` |
| `sdm636-xiaomi-whyred.dtb`（打过 `0001` 补丁） | 57,249 | `3f9b765256b3b84a7163c62a3db0c2a9` |
| 重新打包的 `boot.img` | 25,604,096 | `bb539434ec8239d9f15f6c91b92adde9` |

`Image` 的 md5 对工具链敏感（clang 小版本不同 → 字节不同，功能等价）；
DTB 与打包结果则与工具链无关，任何人照流程做都应得到同样的 md5。
