# Longa BFV 0.2.4 · 源码构建说明

本目录包含 [Longa-BFV-0.2.4.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Longa-BFV-0.2.4.zip) 中 `LongaLAN.exe` 的全部 C# 源码（含跨子网选路、`/31` 与 `/32` 网卡支持、房主分阶段日志、排查摘要脱敏与 164 项内置自检）以及自动化构建脚本 `build.py`。

- **用户文档**：[Longa 0.2.4 私网联机与排查](../../docs/Longa-0.2.4.md)

---

## 环境与输入准备

1. **构建环境**：Windows 10 / 11 x64、Python 3.11+、`.NET Framework 4.8`。
2. **C# 编译器**：默认自动查找 `%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe`，也可用 `--compiler` 指定其他路径。
3. **第三方网络组件目录**：从 [Longa-BFV-0.2.4.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Longa-BFV-0.2.4.zip) 中解压出完整的 `release/engine/` 文件夹（必须包含 `sing-box.exe`、`LICENSE`、`GPL-3.0.txt`、`NOTICE.txt` 和 `sing-box-src.tar.gz`），不要替换为其他版本。

关键文件 SHA-256 参考：

| 文件 | SHA-256 | 说明 |
| --- | --- | --- |
| `release/engine/sing-box.exe` | `3b05bed4dcbfcaf2cea3de786486d8bcc0354582b104a31db67c3a7c27ff9b2c` | 构建脚本强制校验 |
| 发布压缩包 `Longa-BFV-0.2.4.zip` | `9b18c8720286fcaac442b353cef98eadd41cb0a7158c77ba5191dd66cc939104` | 压缩包完整性校验 |

---

## 执行构建

在本目录打开终端，将 `--engine-dir` 替换为你解压出的 `release\engine` 文件夹路径：

```powershell
python -B build.py --engine-dir "D:\Longa-BFV-0.2.4\release\engine"
```

- **产物路径**：默认输出至 `_build/release/`（包含 `LongaLAN.exe`、`LongaTests.exe` 和 `engine/`），测试输出保存至 `_build/tests.txt`，构建元数据记录于 `_build/build-result.json`。
- **防止覆盖**：若输出目录已存在，脚本会直接退出；可使用 `--output <新目录>` 指定其他位置。
- **自动运行验证**：构建脚本会先校验 `sing-box.exe` 哈希与上游许可文件，再编译并自动运行 164 项离线测试与隐藏窗口界面预览（测试用例全部使用示例地址与本机回环，不修改任何游戏配置）。

---

## 说明与复现边界

- 旧版 `.NET Framework` 的 `csc.exe` 每次编译都会写入新的时间戳与模块标识（MVID），因此重编出的 `LongaLAN.exe` SHA-256 与发布版不同属正常行为。
- 实际使用与跨子网排障请见 [Longa 0.2.4 用户文档](../../docs/Longa-0.2.4.md)。
