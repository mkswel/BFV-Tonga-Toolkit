# Tonga.dll V9 管理操作补丁源码

[功能与验证方法](../../docs/Admin-V9.md) · [V8 构建说明](../Tonga-Rules-V8/README.md)

保留仓库中的同级 Tonga-Rules-V8 目录。V9 使用其中的 PE 和 COFF 工具。这里提供管理补丁源码，基础 DLL 仍需单独提供。

1. Windows x64 安装 Python 3.11、Clang 18.1.8，确保 clang 在 PATH 中，或设置 TONGA_CLANG。
2. 从 [V8 发布包](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.20/Tonga-Loadout-V8.zip) 取出 DLL，放到本目录的 `inputs/Tonga.dll`。
3. 在本目录运行下列命令。构建要求 `_build` 尚未存在。脚本核对输入和输出哈希，成品为 `_build/Tonga.dll`。如设置了 TONGA_GAME_SNAPSHOT 并提供文件，脚本也会核对该快照。

```powershell
python -B build_admin.py
python -m pip install unicorn==2.1.4
python -B test_admin.py
```

前两项输入足以重建 DLL。15 项管理流程测试使用模拟游戏对象。可选的 40 项回归还需要按 V8 文档构建出的中间文件、匹配的原版 DLL 和运行时快照。将环境变量 TONGA_ORIGINAL_DLL 与 TONGA_GAME_SNAPSHOT 指向对应文件，然后运行以下命令。最后一个参数为包含 native-repair 的 V8 构建输出目录。

```powershell
python -B regression.py ..\Tonga-Rules-V8\_build
```

无需提交本机输入、游戏快照或构建目录。
