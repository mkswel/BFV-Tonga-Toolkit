# BFV-Tonga-Toolkit

《战地 5》（Battlefield V）Tonga 联机修复包与局域网工具合集（Windows x64）。  
每个组件相互独立，可按需单独下载，也可按下方教程组合使用。

> [!TIP]
> **普通玩家请从 [Releases](https://github.com/mkswel/BFV-Tonga-Toolkit/releases) 下载下方表格中的压缩包**；GitHub 页面自动生成的 `Source code` 压缩包不包含已编译好的 EXE / DLL 文件。

---

## 组件一览与下载

| 组件 | 解决的问题 | 推荐下载 | 详细说明 | 当前状态 |
| --- | --- | --- | --- | --- |
| **Tonga.dll V9** | 房主点击换边无反应、踢人机时可能闪退，包含 V8 功能 | [Tonga-Admin-V9.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Tonga-Admin-V9.zip) | [安装与验证](docs/Admin-V9.md) | 房主测试版，待实机验证 |
| **Tonga.dll V8** | 部署界面武器/配件列表空白、换房或重启后配装丢失、突破模式兵力倍率无效、部分房间规则异常 | [Tonga-Loadout-V8.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.20/Tonga-Loadout-V8.zip) | [安装、说明与回退](docs/Loadout-V8.md) | 推荐（含 V5 全部修复，部分房间规则仍在完善） |
| **Tonga-AllPages 1.0** | 服务器列表只显示第 1 页（最多 100 条），排在后面的房间搜不到 | [Tonga-AllPages-1.0.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-AllPages-1.0.zip) | [使用与原理](docs/AllPages.md) | 可用（修复分页显示不全问题） |
| **Longa BFV 0.2.4** | 支持已有双向路由的跨子网联机、PPP /32 网卡和房主分阶段日志 | [Longa-BFV-0.2.4.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Longa-BFV-0.2.4.zip) | [操作与排查](docs/Longa-0.2.4.md) | 双方同版，跨子网实机验证待完成 |
| **Tonga-Bots 部署包** | 一键安装或更新 Tonga-Bots 人机插件 | [Tonga-Bots-Deploy.7z](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-Bots-Deploy.7z) | [B 站原教程（DmTomHL）](https://www.bilibili.com/video/BV1uJCCzhEUK/) | 原样收录（内附原版启动器） |

- **DLL 只选一个版本。** 日常使用推荐 V8。房主需要测试换边和踢人机时可直接安装 V9，好友无需跟着更换 DLL。只需要武器和配件菜单修复可选 [V5](docs/Loadout.md)。
- **旧版联机工具** [Longa 0.2.1](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Longa-BFV-0.2.1.zip) 仅适用于同一子网，见[旧版说明](docs/Longa.md)。
- **其他入口**：[全部发行版本](https://github.com/mkswel/BFV-Tonga-Toolkit/releases) · [下载包 SHA-256 校验值](SHA256SUMS.txt) · [源码与可复现构建](sources/README.md)

---

## 快速上手：从零开始与好友局域网联机

下面是从零配置环境、开房并与局域网好友联机的完整步骤。如仅需单独修复某一项问题，请直接点上方表格对应的详细说明。

> [!IMPORTANT]
> **双方均使用 Longa 0.2.4。** 同一子网可接收广播。跨子网或使用 PPP 时请手填地址和房号。两台电脑之间须已有双向私网路由，并能访问 Tonga 官方房间服务。

### 一、双方准备工作（房主与好友均需操作）

1. **安装或更新人机插件（可选）**  
   如果打算加 AI 机器人同玩，先下载并运行 [Tonga-Bots-Deploy.7z](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-Bots-Deploy.7z) 中的一键部署脚本。
2. **解压并更新全页启动器**  
   将 [Tonga-AllPages-1.0.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-AllPages-1.0.zip) 解压到**独立文件夹**，运行其中的 `TongaLauncher.exe`。可在右下角切换中文，点击 **可用更新** 完成更新后，**关闭启动器**。
3. **安装 Tonga.dll V8**  
   确认游戏和启动器都已完全退出。在文件资源管理器地址栏输入 `%APPDATA%\TONGA`，先将原有的 `Tonga.dll` 备份（如改名为 `Tonga.dll.bak`），再将 [Tonga-Loadout-V8.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.20/Tonga-Loadout-V8.zip) 解压出的 `Tonga.dll` 复制进去。请保留原有备份和 `Profiles` 文件夹。
4. **准备局域网联机工具**  
   双方完整解压 [Longa-BFV-0.2.4.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Longa-BFV-0.2.4.zip)，使用 `release` 下的 `LongaLAN.exe`，保留同级 `engine` 文件夹。

> [!NOTE]
> 请先更新启动器，再替换 DLL。启动器更新可能覆盖已安装的版本。

### 二、房主开房与开启分享

1. 在 Tonga 中关闭内置代理，设置房间名、地图、模式与规则，主持并进入地图。
2. 打开 Longa，选择好友能够访问的私网网卡，点击「开启私网分享」。出现「分享中」后，点击「复制地址和房号」发给好友。
3. 点击「查看房主日志」跟踪联机过程。窗口和文件包含来源 IP，公开反馈时请用「复制排查摘要」。

### 三、好友查房与加入

1. 先通过 Tonga 启动 BFV 并留在大厅，再以管理员身份打开 Longa。选择实际通往房主的网卡。
2. 粘贴整行地址和房号，点击「核对房间」。核对无误后点击「启用本局内网路由」。
3. 等待「内网路由就绪」，从 Tonga 官方服务器列表加入同一房间。房主可在日志中确认游戏是否已接纳玩家、加载地图。

### 四、结束联机

游戏结束后，请按顺序关闭：**好友先点击「停止内网路由」→ 房主点击「停止分享」→ 最后再关闭 Longa 窗口**。更多局域网排障细节请见 [Longa 0.2.4 使用与排查](docs/Longa-0.2.4.md)。

---

## 使用须知

- **前提环境**：本项目均为非官方修复与工具，使用前需已具备可正常运行的《战地 5》和 Tonga 客户端环境。
- **备份优先**：替换任何文件前请先备份原文件，建议一次只调整一个组件，便于定位问题与回退。
- **留意自动更新**：启动器更新可能会覆写 `Tonga.dll`。如果某次更新后发现武器菜单或本地配装功能失效，重新核对 `Tonga.dll` 的 SHA-256 哈希并在必要时重新替换即可。
- 仅在可信私网使用。Longa 不会打通被隔离的网络。房主可按好友来源限制 TCP/UDP 25000 和游戏 UDP 25200 的访问。
- **问题反馈**：提交 Issue 时请写明使用的组件版本、地图、模式与复现步骤。**请勿**在公开页面贴出个人账号、密码、身份文件、完整配置或含敏感信息的原始日志。

---

## 仓库目录结构

```text
.
├── README.md          # 项目首页、组件下载与快速上手指南
├── SHA256SUMS.txt     # 所有官方发布压缩包的 SHA-256 校验清单
├── docs/              # 各组件详细使用说明、修复原理与排障文档
│   ├── Admin-V9.md    # 管理操作测试版
│   ├── Longa-0.2.4.md # 私网联机与房主日志
│   ├── Loadout-V8.md  # Tonga.dll V8（主力推荐）
│   ├── Loadout.md     # Tonga.dll V5（轻量旧版）
│   ├── AllPages.md    # 服务器浏览器全页修复
│   └── Longa.md       # Longa 0.2.1 旧版说明
└── sources/           # 源码、可复现构建脚本与回归验证记录（面向开发者）
```
