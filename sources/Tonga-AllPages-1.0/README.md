# Tonga-AllPages 1.0 · 源码构建说明

本目录包含 [Tonga-AllPages-1.0.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-AllPages-1.0.zip) 的分页补丁源码与二进制修补脚本：`src/pages.c` 实现逐页请求、按房间 ID 去重与结果合并，`src/build.py` 将编译产物修补到原版启动器副本中。

---

## 环境与输入准备

1. **构建环境**：Windows x64、Python 3.11+、PATH 中可用的 `clang` 与 `lld-link`。如需与发布版**逐字节一致**，请使用 **LLVM / Clang 18.1.8**。
2. **输入文件**：需自行准备未修改的原版 `TongaLauncher.exe`，其 SHA-256 必须为：

```text
09bea5a42bd9fda84d679d144942b05a3ad4a9b33745450daa3c60a9d326232f
```

---

## 执行构建

在本目录打开终端，替换原版启动器路径后运行：

```powershell
python -B build.py --original-launcher "D:\Tonga\TongaLauncher.exe"
```

- **产物路径**：默认输出为 `_build/release/TongaLauncher.exe`，元数据位于 `_build/build-result.json`。原版输入文件只读不修改；若输出目录已存在脚本会停止，可用 `--output <新目录>` 指定路径。
- **自动哈希校验**：脚本会强制校验生成结果是否与已发布版本逐字节一致：

```text
2abc43eeaaeb2f79d20fd73b340d9b269a387bdd719e89f29b964770d8bced21
```

---

## 可选：运行离线仿真测试

安装 Unicorn 仿真依赖后，在构建命令中加上 `--test`：

```powershell
python -m pip install unicorn==2.1.4
python -B build.py --original-launcher "D:\Tonga\TongaLauncher.exe" --output "_build\with-tests" --test
```

离线回归使用模拟网络响应测试单页、多页合并、跨页去重、空列表、异常响应与 12 页上限，不启动 Tonga 或游戏，也不访问实时网络（`src/test_release.py` 另提供可选的 `--live` 公开接口回放参数，默认构建不会触发）。

---

## 说明与边界

- 本目录仅提供分页补丁模块与修补脚本，不包含原版启动器本体；修补后的副本将不再保有原版数字签名。
- 文件逐字节一致与离线仿真仅用于验证补丁逻辑复现，使用说明与限制请见 [AllPages 用户文档](../../docs/AllPages.md)。
