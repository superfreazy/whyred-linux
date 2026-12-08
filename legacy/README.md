# legacy —— 中间版本与废弃配置

**这里没有任何东西该被刷进手机。** 目录用于把调试过程中的中间产物从工作区隔离出来，
避免以后编新模块时拿错文件。二进制不入库（`.gitignore` 已排除），只在本机留档。

三层隔离：

| 层 | 目录 | 含义 |
|---|---|---|
| 最终使用 | `../releases/` | 已刷进设备并验证过的产物 |
| 构建原料 | `../build-inputs/` | 打包镜像要用的输入（initramfs、你自己的原厂 boot） |
| 废弃 | `legacy/`（本目录） | 过程中被取代的镜像、模块、配置 |

编译新东西时只读 `releases/` 与 `config/`，不会碰到这里。

- 最终 boot 镜像：`../releases/boot-7.0.14-sdm660-landlock.img`（md5 `bb539434…`）
- 最终模块：`../releases/qcom_smbx-7.0.14-sdm660-v2.ko.zst`（md5 `9df73f41…`）

## 版本梳理

### boot 镜像

| 文件 | 大小 | md5 | 是什么 | 为什么不能用 |
|---|---|---|---|---|
| `boot217-current.img` | 25,776,128 | `953f06ae…` | 改动前的设备 boot：原厂内核 + 4.408 V DTB + 原厂 initramfs | 没有 Landlock；**但可作 `pack-boot-img.py --template` 的 header 来源** |
| `boot217-4150mv.img` | 25,776,128 | `cc908d0c…` | 只降了 DTB 电压（4.408→4.082 V），内核仍是原厂 | 无 Landlock |
| `boot217-current-landlockpre.img` | 25,776,128 | `cc908d0c…` | 同上，刷 Landlock 前的分区备份副本 | 与上一行同内容 |
| `boot217-landlock.img` | 25,890,816 | `253f09de…` | Landlock 内核，但 initramfs 里 26 个模块有 **25 个仍带 `.BTF`** | 开机 `failed to validate module: -22` 刷屏、WiFi 全断 |
| `boot217-landlock-v2.img` | 25,890,816 | `253f09de…` | 同上副本 | 同上 |
| `boot217-landlock-nobtf.img` | 25,604,096 | `bb539434…` | **与最终镜像逐字节相同**，只是文件名不同 | 不是"废弃"，是重复副本；请用 `../releases/` 里那份 |

> `253f09de…` 这一版最容易误用：文件名看着像"Landlock 完成版"，实际是 BTF 未处理的那一版。
> 判别方法：`md5sum` 是 `bb539434…` 才对。

### 内核模块

| 文件 | 大小 | md5 | 是什么 | 为什么不能用 |
|---|---|---|---|---|
| `qcom_smbx.ko` | 331,632 | `8d01320c…` | v1 源码编译产物（未压缩、未部署） | 默认 `charge_end_soc=0`，无 `module_param_cb`、无 1 Hz 重试 |
| `qcom_smbx_s2.ko.zst` | 113,063 | `bc4b51bd…` | v1 压缩版 | 同上，且带 `.BTF` |
| `qcom_smbx_nobtf.ko.zst` | 112,393 | `b3a555f8…` | v1 剥 BTF 后版本，曾短暂上机 | 已被 v2 取代（`9df73f41…`） |
| `s2_qcom_smbx.patch` | 4,174 | — | v1 源码补丁 | 已被 `../config/kernel/patches/0002-…patch`（v2）取代 |

### 配置与 initramfs

| 文件 | 是什么 | 为什么不能用 |
|---|---|---|
| `dev217-landlock.config` | 从设备拉的配置副本，`olddefconfig` 后**并未**打开 Landlock | 废弃；正确配置是 `../config/kernel/config-7.0.14-sdm660-landlock` |
| `initramfs_copy` | 手工换模块时的新旧 initramfs 对照（旧） | 中间物 |
| `initramfs_new` | 同上（新） | 中间物；最终版在 `../build-inputs/initramfs-7.0.14-sdm660.cpio.zst` |
| `wifi_btf_work/` | 19 个 WiFi/QMI 模块逐个剥 BTF 的工作目录 + 未重打包的 641 模块包 | 逐模块处理的做法已被"全量剥"取代；正式包在 `../releases/` |

## 判定规则（编完新东西先看这三条）

1. **boot 镜像**：`md5sum` 是 `bb539434ec8239d9f15f6c91b92adde9`，或你自己新编的、
   且 `scripts/verify/verify-boot-img.py` 输出 `RESULT: PASS`。
2. **模块**：`llvm-readelf -SW *.ko | grep this_module` 必须是 `000500`，
   `modinfo | grep vermagic` 必须是 `7.0.14-sdm660 SMP preempt mod_unload aarch64`，
   且 `.BTF` 段数为 0。
3. **配置**：用 `../config/kernel/config-7.0.14-sdm660-landlock`，不要用这里的任何 `.config`。
