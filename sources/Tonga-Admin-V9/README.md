# Tonga.dll V9 · 房主管理补丁源码与构建说明

本目录包含 [Tonga-Admin-V9.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Tonga-Admin-V9.zip) 的房主管理补丁源码（`admin.c`）、构建脚本（`build_admin.py`）与离线单元测试（`test_admin.py`、`regression.py`）。

- **用户文档**：[Tonga.dll V9 安装与验证说明](../../docs/Admin-V9.md)
- **基础工具链**：构建复用同级目录 [Tonga-Rules-V8](../Tonga-Rules-V8/README.md) 中的 PE 与 COFF 工具，请保留仓库的同级目录结构。

---

## 环境与输入准备

1. **构建环境**：Windows x64、Python 3.11+、**LLVM / Clang 18.1.8**（确保 `clang` 在 PATH 中，或通过环境变量 `TONGA_CLANG` 指定路径）。
2. **输入文件**：从 [V8 发布包](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.20/Tonga-Loadout-V8.zip)（或由 [Tonga-Rules-V8](../Tonga-Rules-V8/README.md) 自行复现构建）取出 `Tonga.dll`，放置到本目录的 `inputs/Tonga.dll`。

输入与输出 SHA-256（构建脚本自动强制校验）：

| 文件 | SHA-256 |
| --- | --- |
| 输入 `inputs/Tonga.dll` (V8) | `157c2f2796cd4b0fa95f446dd26fbd7fb63e05385ebd88802d497cb7f5503eea` |
| **输出 `_build/Tonga.dll` (V9)** | `b0b155e1554cab009686973aea4d479a4bf5e4b1a21aabb69d99aa421f935dc8` |

---

## 执行构建与单元测试

在本目录打开终端运行以下命令（构建要求 `_build` 目录尚未存在；如设置了 `TONGA_GAME_SNAPSHOT` 且文件存在，脚本也会同步核对该快照哈希）：

```powershell
python -B build_admin.py
python -m pip install unicorn==2.1.4
python -B test_admin.py
```

- **产物路径**：`_build/Tonga.dll` 与 `_build/manifest.json`（已自动通过输入与输出 SHA-256 逐字节一致性校验）。
- **单元测试**：`test_admin.py` 运行 15 项房主管理流程测试（使用模拟游戏对象，不需要游戏内存快照）。

---

## 可选：运行既有功能全量回归（40 项）

如需对 V9 额外验证继承自 V5/V6/V8 的 40 项既有回归测试，需具备：

1. 按 [Tonga-Rules-V8 说明](../Tonga-Rules-V8/README.md) 构建出的 V8 输出目录（包含 `native-repair/rules-v7/Tonga.dll` 等中间文件）；
2. 匹配的原版 `Tonga.dll`（环境变量 `TONGA_ORIGINAL_DLL`）；
3. 匹配的私有 BFV 运行时快照（环境变量 `TONGA_GAME_SNAPSHOT`，不随公开仓库分发）。

设置好环境变量后，将 V8 构建输出目录作为参数运行：

```powershell
python -B regression.py ..\Tonga-Rules-V8\_build
```

> 请勿将本机 `inputs/`、游戏快照或 `_build/` 目录提交到公共仓库（已在 `.gitignore` 中忽略）。
