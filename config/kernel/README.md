# 内核源码、配置与补丁

## 1. 源码

| 项目 | 值 |
|---|---|
| 仓库 | <https://github.com/sdm660-mainline/linux> |
| tag | `v7.0.14-sdm660` |
| 包内目录名 | `linux-7.0.14-sdm660`（无前导 `v`） |
| 下载 | <https://github.com/sdm660-mainline/linux/archive/refs/tags/v7.0.14-sdm660.tar.gz> |
| sha512 | `83f7e717b8adc9049e828a27629e7347be2fa0aef6c8404608059410cebaafa0c2659317b615634fbd5d83f9a245bcf1a64e5d2cd0d8e3ec8aeaa3dcf0e51298` |
| 许可 | GPL-2.0-only |
| 打包配方 | postmarketOS `pmaports` → `device/testing/linux-postmarketos-qcom-sdm660/APKBUILD`（`7.0.14-r2`） |

源码**不复制进本仓库**（249 MB，且上游已有）。`pmbootstrap` 用户也可以直接从缓存取：
`~/.local/var/pmbootstrap/cache_distfiles/linux-v7.0.14-sdm660.tar.gz`。

上游 `APKBUILD` 的编译方式与本项目一致，只是它产出 `Image.gz`，本项目需要未压缩的 `Image`：

```
make ARCH=arm64 LLVM=1 olddefconfig
make ARCH=arm64 LLVM=1 Image
```

## 2. 配置

| 文件 | 来源 | 用途 |
|---|---|---|
| `config-7.0.14-sdm660-stock` | 设备 `/proc/config.gz` 原样导出（220,081 B） | 基线：设备出厂/发行版配置 |
| `config-7.0.14-sdm660-landlock` | 从最终 `vmlinux` 用 `scripts/extract-ikconfig` 提取（220,005 B） | 本项目实际使用的配置 |
| `landlock.diff` | 上面两者的 diff（34 行） | 看清楚到底改了什么 |

差异只有三类：

1. `CONFIG_SECURITY_LANDLOCK=y` —— 目的本身。Landlock 是 built-in LSM，**不能编成模块**，
   所以只能全量重编内核。
2. `CONFIG_SECURITY_NETWORK=y` —— Landlock 的强制依赖（`security/landlock/Kconfig` 里 `select`），
   无法避免。
3. 工具链版本号刷新（clang 23.1.3→23.1.6、pahole 132→125），由 `olddefconfig` 自动写入。

> 第 3 条不是"顺便升级"，是**必须知道的副作用**：`pahole` 从 132 变成 125 之后，
> rootfs 里 641 个原厂模块的 `.BTF` 全部与新内核不匹配，会以 `-22` 被拒载。
> 这就是为什么换内核必须同时全量剥 BTF（见 [../docs/06](../docs/06-lessons.md) 第 13 条）。

## 3. 补丁

### `patches/0001-dts-whyred-charge-voltage.patch`

```diff
-		voltage-max-design-microvolt = <4408000>;
+		voltage-max-design-microvolt = <4082304>;
```

只改一处，把充电 IC 的恒压目标从 4.408 V 降到 4.082 V。
`qcom_smbx.c` 用它算 `FLOAT_VOLTAGE_CFG`（`(V - 3487500) / 7500 + 1`），
所以这一个数就决定了满充电压；电量计不读这个属性，改它不会让 `capacity` 失真。

应用后 `dtc` 编出的 DTB 应为 57,249 B、md5 `3f9b765256b3b84a7163c62a3db0c2a9`。

### `patches/0002-qcom_smbx-charge-limiter.patch`

给 `drivers/power/supply/qcom_smbx.c` 加一个 1 Hz 的电量滞回停充逻辑，
参数 `charge_end_soc`（默认 95）/ `charge_resume_soc`（默认 85）。行为说明见
[../docs/09](../docs/09-charge-limit.md)。

**关于这个补丁的来历**（重要）：设备上跑的 v2 模块是在这份补丁的早期版本上编出来的，
早期版本的源码没有留存，本文件是按最终二进制的符号、字符串与行为重建的。
重建后编译验证：

| 检查项 | 结果 |
|---|---|
| `.gnu.linkonce.this_module` | `0x500` ✓ |
| vermagic | `7.0.14-sdm660 SMP preempt mod_unload aarch64` ✓ |
| 参数 | `charge_end_soc` / `charge_resume_soc` ✓ |
| 符号 | `cl_param_set` / `cl_param_ops` / `smb_charge_limit_worker` / `cl_chip` ✓ |
| `dmesg` 字符串 | 与预编译版完全一致 ✓ |
| 剥 BTF 后体积 | 332,168 B（预编译版 331,632 B，差 0.16%） |

也就是说：**源码与预编译二进制功能等价，但不是同一份字节**。要以设备实测为准时，
请用 `releases/qcom_smbx-7.0.14-sdm660-v2.ko.zst`。

## 4. 验收

```bash
# 内核
ls -l arch/arm64/boot/Image                                   # 32,483,840 B
grep -cE 'landlock_(create_ruleset|add_rule|restrict_self)' System.map   # 3
./scripts/extract-ikconfig vmlinux | grep -E 'LANDLOCK|SECURITY_NETWORK' # 都是 =y

# 模块
llvm-readelf -SW drivers/power/supply/qcom_smbx.ko | grep this_module    # 000500
modinfo drivers/power/supply/qcom_smbx.ko | grep vermagic                # 7.0.14-sdm660 SMP preempt mod_unload aarch64
```
