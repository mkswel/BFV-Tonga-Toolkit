# 源码与可复现构建

本目录面向开发者与希望自行审计、复现发布产物的用户，收录了各发布组件的修复源码、构建脚本与离线测试。**普通玩家无需自行编译，直接前往 [Releases](https://github.com/mkswel/BFV-Tonga-Toolkit/releases) 下载成品压缩包即可。**

---

## 目录一览

| 目录 | 对应发布包 | 构建方式 | 复现标准 |
| --- | --- | --- | --- |
| [Longa-BFV-0.2.4](Longa-BFV-0.2.4/README.md) | `Longa-BFV-0.2.4.zip` | C# 源码与包内 release/engine | 编译、164 项测试与界面预览 |
| [Tonga-Admin-V9](Tonga-Admin-V9/README.md) | `Tonga-Admin-V9.zip` | 从已校验的 V8 构建，复用仓库 V8 工具 | DLL 逐字节一致 |
| [Longa-BFV-0.2.1](Longa-BFV-0.2.1/README.md) | `Longa-BFV-0.2.1.zip` | 编译完整 C# 程序，并复用发布包中的 `engine` 组件 | 源码一致、编译与自检通过（见下方说明） |
| [Tonga-AllPages-1.0](Tonga-AllPages-1.0/README.md) | `Tonga-AllPages-1.0.zip` | 编译 C 分页模块并修补指定原版 `TongaLauncher.exe` 副本 | 与发布版 `TongaLauncher.exe` **逐字节一致** |
| [Tonga-Rules-V8](Tonga-Rules-V8/README.md) | `Tonga-Loadout-V8.zip` | 从指定原版 `Tonga.dll` 依次构建 V6 → V7 → V8 | 与发布版 `Tonga.dll` **逐字节一致** |

- 详细的离线构建与回归验证记录见 [VERIFICATION.md](VERIFICATION.md)。
- **关于构建输入**：`Tonga-AllPages-1.0` 和 `Tonga-Rules-V8` 提供的是新增补丁模块源码与二进制修补脚本，构建时需要用户自行提供哈希匹配的原版 Tonga 文件（不会修改输入文件，也无法脱离原版独立编译整个 Tonga）。

---

## 通用构建环境

已验证的可复现工具链：

- **操作系统**：Windows 10 / 11 x64
- **Python**：3.11.5（用于运行各组件 `build.py` 与测试脚本）
- **C / 汇编工具链**：LLVM / Clang `18.1.8`（含 `clang` 与 `lld-link`，用于 AllPages 与 V8 的逐字节复现）
- **C# 编译器**：Windows 自带 `.NET Framework 4.8` 编译器（`Framework64/v4.0.30319/csc.exe`，用于 Longa）
- **可选仿真依赖**：`unicorn==2.1.4`（仅在运行离线 CPU 仿真回归测试时需要）

### 可复现性说明

- **AllPages 1.0 与 Tonga.dll V8**：构建脚本会自动校验每一步产物的 SHA-256，与对应 Releases 中的二进制完全一致才会通过。
- **Longa BFV 0.2.1 和 0.2.4**：旧版 .NET Framework `csc.exe` 每次编译都会写入新的 PE 时间戳和模块标识（MVID），因此重编出的 EXE 哈希与发布版不同属正常现象，以源码一致、编译零警告通过和内置自检通过作为复现依据。

---

## 许可与第三方组件声明

- 公开修复模块源码不改变《战地 5》、Tonga 原版或任何第三方组件的既有版权与许可。本目录不包含原版 `TongaLauncher.exe`、原版 `Tonga.dll` 或任何游戏本体文件。
- Longa 使用未修改的第三方网络组件 `sing-box 1.14.9`。其上游来源、许可证与对应源码归档随 0.2.4 发布包的 `release/engine/` 目录提供（包含 `LICENSE`、`GPL-3.0.txt`、`NOTICE.txt`、`sing-box-src.tar.gz`），源码仓库不重复存放该二进制包；构建脚本在打包时会校验这些文件是否齐全。
