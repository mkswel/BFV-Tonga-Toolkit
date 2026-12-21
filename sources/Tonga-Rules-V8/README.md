# Tonga.dll V8 源码复现

对应 [V8 发布包](https://github.com/mkswel/Tonga-fix-2026/releases/download/v2026.12.20/Tonga-Loadout-V8.zip)。包括武器与配件菜单、本地配装保存、突破模式票数和五项房间规则的修复源码，以及生成 DLL 的脚本。

## 目录依赖

| 路径 | 作用 |
| --- | --- |
| native-repair/menu-v5/roster.c | 原生部署菜单武器与配件列表修复 |
| native-repair/local-v6/profile.c | 真人配装本地保存与恢复 |
| native-repair/local-v6/fingerprints.h | 发布版使用的游戏函数版本指纹 |
| native-repair/rules-v7/rules.s | 突破模式票数读取修复 |
| native-repair/rules-v8/room.c | 五项房间规则应用与同步 |
| native-repair/build_native_candidate.py | 必要的 COFF 读取与重定位公共代码 |
| native-repair/pe_trace.py | PE 读取和原有离线检查支持 |

生成顺序为原版 DLL → V6 → V7 → V8。中间产物均在新构建目录生成，不依赖工作区里的历史 DLL。

## 输入与环境

Windows x64、Python 3.11、LLVM/Clang 18.1.8。clang 在 PATH 中，也可以使用 --clang 指定。

需要自行提供未经修改的原版 Tonga.dll。SHA-256 必须为

~~~text
c6bd9a7ea94fb8bfa1c7dfbb52257fb95c7aa5977c4d4a469b6c648e64444164
~~~

已安装的 V5 或 V8 不满足这一输入要求。可使用自己保留的原版备份，构建脚本不会修改它。

## 构建

在本目录执行，按实际位置修改输入路径。

~~~text
python -B build.py --original-dll "D:\Tonga-original\Tonga.dll"
~~~

最终文件为 _build/release/Tonga.dll，构建记录为 _build/build-result.json。目录已经存在时停止，可通过 --output 指定新目录。

脚本逐级验证产物哈希，任意一级与已发布版本不一致即报错。

| 产物 | SHA-256 |
| --- | --- |
| V6 | 55831764007e517145c7e94abe2af6cfbdf195643cbbc8c7bb5d5931fe9f3817 |
| V7 | e4419a0cbd65025903438519caaa72288d568eed70ed374f07d1d4937efb846c |
| V8 | 157c2f2796cd4b0fa95f446dd26fbd7fb63e05385ebd88802d497cb7f5503eea |

## 为什么普通构建不需要游戏内存快照

原工作区从已验证的 BFV 快照生成 fingerprints.h。这里保留了发布版所用的完整指纹头文件，编译时直接使用。保留的运行时函数指纹检查与发布版相同，原版 DLL 的哈希检查和各级产物哈希检查也继续执行。

因此，重建已发布 DLL 无须上传或重新生成整份游戏内存快照。这次调整只涉及构建输入和路径配置，最终 DLL 仍须与原发布版逐字节一致。

## 可选离线回归

原有菜单、配装和规则的 Unicorn 回放需要匹配的私有 BFV 运行时快照。快照包含游戏映像与运行数据，不随仓库发布。没有该文件仍可重建 DLL，但不能执行这组回放。

~~~text
python -m pip install unicorn==2.1.4
python -B build.py --original-dll "D:\Tonga-original\Tonga.dll" --output "_build\with-tests" --test-snapshot "D:\PrivateTestInput\bfv-runtime.bin"
~~~

快照校验值为

~~~text
b4a6df1eded0cf5b4c0aecbabdc69586fc916919c470251c41e08c404593bae8
~~~

该选项执行 V8 房间规则测试、菜单和配装回归，以及 Windows 文件保存测试。存储测试使用新建临时目录，不写入真实玩家配装。PE 查看工具的反汇编命令可另行安装 capstone==5.0.9，普通构建不依赖它。

## 验证边界

这是针对指定原版 DLL 和游戏版本的修复模块源码，不是整个 Tonga 或 BFV 的源代码。产物哈希一致能确认重建了同一 DLL，不能扩大原版 V8 的实际游戏验证范围。具体问题和已知验证状态见 [V8 说明](../../docs/Loadout-V8.md)。
