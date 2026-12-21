# 源码与复现

这里收录三个指定发布版本的修复源码、构建入口和离线测试。原有 Releases 和下载包保持不变。

| 目录 | 对应版本 | 构建方式 |
| --- | --- | --- |
| [Longa-BFV-0.2.1](Longa-BFV-0.2.1) | 好友联机整合包里的原版 0.2.1 | 编译完整 C# 程序，复用发布包里的网络组件 |
| [Tonga-AllPages-1.0](Tonga-AllPages-1.0) | 全页服务器列表启动器 1.0 | 编译分页模块，应用到指定原版启动器的副本 |
| [Tonga-Rules-V8](Tonga-Rules-V8) | 已发布 Tonga.dll V8 | 从指定原版 DLL 依次生成 V6、V7、V8 |

AllPages 和 V8 包含新增模块的源码及二进制修改脚本。两者需要使用者自行提供匹配的原版文件，不能从这些源码独立编译整个原版 Tonga。各目录的 README 列出输入哈希、依赖、命令和验证边界。

## 构建环境

本次验证使用 Windows x64、Python 3.11.5、LLVM/Clang 18.1.8。C# 编译使用 Windows 中的 .NET Framework 编译器。可选的仿真回归测试使用 Unicorn 2.1.4。

AllPages、V8 的构建入口会检查产物是否与已发布文件的 SHA-256 完全一致。旧版 C# 编译器生成新的时间戳和模块标识，Longa 以源码一致、编译通过和测试通过作为复现依据，不承诺整个 EXE 的哈希一致。

## 第三方与授权

源码公开不改变 Tonga、BFV 或第三方组件的原有权利。此目录不包含原版 Tonga 启动器、原版 DLL 或游戏文件，也未替原作者授予额外许可。

Longa 使用的 sing-box 保持发布包中的原始版本。它的上游来源、版本、许可证和源码归档信息见下载包的 engine/NOTICE.txt、LICENSE、GPL-3.0.txt 和 sing-box-src.tar.gz。构建脚本会检查这些配套文件，不在源码目录重复上传该组件。
