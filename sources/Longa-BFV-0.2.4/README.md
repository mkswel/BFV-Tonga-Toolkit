# Longa BFV 0.2.4 源码

[联机与排查](../../docs/Longa-0.2.4.md) · [下载 0.2.4](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Longa-BFV-0.2.4.zip)

Windows x64 需要 Python 3.11 和 .NET Framework 4.8。解压发布包，保留完整的 release/engine 目录，在本源码目录运行以下命令并按实际位置调整路径。

```powershell
python build.py --engine-dir "D:\Longa\release\engine"
```

脚本校验网络组件和许可文件，编译测试程序并运行 164 项测试，生成 `_build/release/LongaLAN.exe` 和窗口预览。再次构建请用 `--output` 指定新目录。旧版编译器写入时间戳和模块标识，重新编译的 EXE 哈希可能不同。测试地址均为示例，程序运行时读取所选网卡。
