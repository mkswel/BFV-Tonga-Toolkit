# Longa BFV 0.2.1 · 源码构建说明

本目录包含 [Longa-BFV-0.2.1.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Longa-BFV-0.2.1.zip) 中 `LongaLAN.exe` 的全部 7 份 C# 源码（界面、查房、局域网广播、路由引擎管理与内置自检）以及自动化构建脚本 `build.py`。

---

## 环境与输入准备

1. **构建环境**：Windows 10 / 11 x64、Python 3.11+、`.NET Framework 4.8`。
2. **C# 编译器**：默认自动查找 `%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe`，也可用 `--compiler` 指定其他路径。
3. **第三方网络组件目录**：从 [Longa-BFV-0.2.1.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Longa-BFV-0.2.1.zip) 中解压出完整的 `engine/` 文件夹（必须包含 `sing-box.exe`、`LICENSE`、`GPL-3.0.txt`、`NOTICE.txt` 和 `sing-box-src.tar.gz`），不要替换为其他版本。

关键文件 SHA-256 参考：

| 文件 | SHA-256 | 说明 |
| --- | --- | --- |
| `engine/sing-box.exe` | `3b05bed4dcbfcaf2cea3de786486d8bcc0354582b104a31db67c3a7c27ff9b2c` | 构建脚本强制校验 |
| 发布版 `LongaLAN.exe` | `e161ce028add0cd0a31d97e72667d0f1106be3b49d944dfbea35c4e922d9b9e4` | 仅供参考（见下文说明） |

---

## 执行构建

在本目录打开终端，将 `--engine-dir` 替换为你解压出的 `engine` 文件夹路径：

```powershell
python -B build.py --engine-dir "D:\Longa-BFV-0.2.1\engine"
```

- **产物路径**：默认输出至 `_build/release/`（包含 `LongaLAN.exe`、`LongaTests.exe` 和 `engine/`），构建元数据记录于 `_build/build-result.json`。
- **防止覆盖**：若输出目录已存在，脚本会直接退出；可使用 `--output <新目录>` 指定其他位置。
- **自动运行验证**：构建完成后会自动执行 `LongaTests.exe`（仅使用本机回环地址，无需启动游戏或联网）与隐藏窗口界面预览（图片输出至 `_build/work/`，只读检查本机网卡与 TONGA 日志，不修改任何游戏配置）。

---

## 说明与验证边界

- 旧版 `.NET Framework` 的 `csc.exe` 每次编译都会生成新的时间戳与模块标识（MVID），因此重新编译得到的 `LongaLAN.exe` SHA-256 与发布版不同属正常行为。
- 内置自检涵盖配置校验、日志状态解析、查房逻辑与 32 次 UDP 回环收发，但无法替代两台物理电脑实际进图与重连的联机测试。关于实际使用与排障请见 [Longa 用户文档](../../docs/Longa.md)。
