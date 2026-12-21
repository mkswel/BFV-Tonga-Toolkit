# Tonga.dll V8 · 源码构建说明

本目录包含 [Tonga-Loadout-V8.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.20/Tonga-Loadout-V8.zip) 的全部补丁源码与逐级构建脚本，涵盖武器与配件菜单修复、本地配装保存、突破模式初始兵力及五项房间规则同步。

---

## 模块结构

构建流水线按 **原版 `Tonga.dll` → V6 → V7 → V8** 的顺序在独立输出目录中依次生成，不依赖任何历史预编译 DLL：

| 路径 | 职责 |
| --- | --- |
| `native-repair/menu-v5/roster.c` | 原生部署菜单武器与配件列表空白修复 |
| `native-repair/local-v6/profile.c` | 玩家配装本地双文件持久化与自动恢复 |
| `native-repair/local-v6/fingerprints.h` | 目标游戏函数的运行时版本指纹定义 |
| `native-repair/rules-v7/rules.s` | 突破模式进攻方初始兵力倍率读取修复 |
| `native-repair/rules-v8/room.c` | 五项房间规则记录、应用与覆盖恢复 |
| `native-repair/build_native_candidate.py` | 公共 COFF 对象解析与重定位工具 |
| `native-repair/pe_trace.py` | PE 结构读取与离线检查辅助工具 |

---

## 环境与输入准备

1. **构建环境**：Windows x64、Python 3.11+、**LLVM / Clang 18.1.8**（默认读取 PATH 中的 `clang`，也可用 `--clang` 指定完整路径）。
2. **输入文件**：需自行准备未修改的原版 `Tonga.dll`（已安装过 V5 或 V8 的文件不符合要求，请使用保留的原版备份；脚本以只读方式读取，不会修改原文件），其 SHA-256 必须为：

```text
c6bd9a7ea94fb8bfa1c7dfbb52257fb95c7aa5977c4d4a469b6c648e64444164
```

---

## 执行构建

在本目录打开终端，替换原版 `Tonga.dll` 路径后运行：

```powershell
python -B build.py --original-dll "D:\Tonga-original\Tonga.dll"
```

- **产物路径**：最终 DLL 输出至 `_build/release/Tonga.dll`，构建记录位于 `_build/build-result.json`。若输出目录已存在，脚本会直接退出，可通过 `--output <新目录>` 指定路径。
- **逐级哈希校验**：脚本会校验每一阶段产物是否与发布版逐字节一致，任意一级不匹配即报错中止：

| 阶段 | 产物 SHA-256 |
| --- | --- |
| V6（菜单 + 本地配装） | `55831764007e517145c7e94abe2af6cfbdf195643cbbc8c7bb5d5931fe9f3817` |
| V7（新增突破兵力） | `e4419a0cbd65025903438519caaa72288d568eed70ed374f07d1d4937efb846c` |
| **V8（最终发布版）** | `157c2f2796cd4b0fa95f446dd26fbd7fb63e05385ebd88802d497cb7f5503eea` |

> [!NOTE]
> **为什么普通构建不需要游戏内存快照？**  
> 仓库已直接包含发布版使用的游戏函数指纹头文件 `native-repair/local-v6/fingerprints.h`，编译时会直接引用并保留与发布版完全一致的运行时指纹校验，因此重建与发布版逐字节一致的 `Tonga.dll` 无需额外提供游戏内存快照。

---

## 可选：运行离线仿真回归

菜单、配装与规则的 Unicorn 离线回放测试需要一份与目标游戏版本匹配的私有 BFV 运行时快照（含游戏映像与运行数据，因版权原因不随仓库分发）。无该文件不影响正常构建，仅无法运行回放测试。

若你持有匹配快照（SHA-256 为 `b4a6df1eded0cf5b4c0aecbabdc69586fc916919c470251c41e08c404593bae8`），可按如下方式运行回归：

```powershell
python -m pip install unicorn==2.1.4
python -B build.py --original-dll "D:\Tonga-original\Tonga.dll" --output "_build\with-tests" --test-snapshot "D:\Path\To\bfv-runtime.bin"
```

该选项将依次运行 V8 房间规则回归、菜单与配装回归以及 Windows 原生存储测试（存储测试仅在临时目录执行，不触碰真实玩家的 `Profiles` 目录）。如需使用 `pe_trace.py` 的反汇编辅助功能，可额外安装 `capstone==5.0.9`。

---

## 说明与边界

- 本目录仅包含面向指定原版 `Tonga.dll` 和游戏版本的补丁模块源码，并非 Tonga 或《战地 5》的完整源码。
- 产物逐字节一致仅用于证明源码可完整复现已发布的 V8 DLL；实际功能表现、使用方式与已知限制请见 [Tonga.dll V8 用户文档](../../docs/Loadout-V8.md)。
