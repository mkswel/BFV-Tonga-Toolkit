# BFV-Tonga-Toolkit

《战地 5》（Battlefield V）Tonga 联机修复包与局域网工具合集（Windows x64）。  
每个组件相互独立，可按需单独下载，也可按下方教程组合使用。

> [!TIP]
> **普通玩家请从 [Releases](https://github.com/mkswel/BFV-Tonga-Toolkit/releases) 下载下方表格中的压缩包**；GitHub 页面自动生成的 `Source code` 压缩包不包含已编译好的 EXE / DLL 文件。

---

## 组件一览与下载

| 组件 | 解决的问题 | 推荐下载 | 详细说明 | 当前状态 |
| --- | --- | --- | --- | --- |
| **Tonga.dll V8** | 部署界面武器/配件列表空白、换房或重启后配装丢失、突破模式兵力倍率无效、部分房间规则异常 | [Tonga-Loadout-V8.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.20/Tonga-Loadout-V8.zip) | [安装、说明与回退](docs/Loadout-V8.md) | 推荐（含 V5 全部修复，部分房间规则仍在完善） |
| **Tonga-AllPages 1.0** | 服务器列表只显示第 1 页（最多 100 条），排在后面的房间搜不到 | [Tonga-AllPages-1.0.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-AllPages-1.0.zip) | [使用与原理](docs/AllPages.md) | 可用（修复分页显示不全问题） |
| **Longa BFV 0.2.1** | 同一子网局域网内能搜到好友房间，但加入失败或进图前掉线 | [Longa-BFV-0.2.1.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Longa-BFV-0.2.1.zip) | [局域网联机与排查](docs/Longa.md) | 实验版（仅支持同一子网联机） |
| **Tonga-Bots 部署包** | 一键安装或更新 Tonga-Bots 人机插件 | [Tonga-Bots-Deploy.7z](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-Bots-Deploy.7z) | [B 站原教程（DmTomHL）](https://www.bilibili.com/video/BV1uJCCzhEUK/) | 原样收录（内附原版启动器） |

- **关于 V8 与 V5**：V8 已完整包含 V5 的武器/配件菜单修复，并新增本地配装保存、突破模式兵力与房间规则修复。两者共用 `Tonga.dll` 文件名，新用户直接下载 V8 即可；如仅需最精简的菜单修复，可在 [v2026.12.18](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/tag/v2026.12.18) 下载 V5（见 [V5 说明](docs/Loadout.md)）。
- **其他入口**：[全部发行版本](https://github.com/mkswel/BFV-Tonga-Toolkit/releases) · [下载包 SHA-256 校验值](SHA256SUMS.txt) · [源码与可复现构建](sources/README.md)

---

## 快速上手：从零开始与好友局域网联机

下面是从零配置环境、开房并与局域网好友联机的完整步骤。如仅需单独修复某一项问题，请直接点上方表格对应的详细说明。

> [!IMPORTANT]
> **Longa BFV 0.2.1 仅支持同一子网下的联机**（房主与好友必须处于同一个私有 IPv4 子网且可互访，例如连接同一路由器/网段），不支持跨子网或异地公网直连。

### 一、双方准备工作（房主与好友均需操作）

1. **安装或更新人机插件（可选）**  
   如果打算加 AI 机器人同玩，先下载并运行 [Tonga-Bots-Deploy.7z](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-Bots-Deploy.7z) 中的一键部署脚本。
2. **解压并更新全页启动器**  
   将 [Tonga-AllPages-1.0.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-AllPages-1.0.zip) 解压到**独立文件夹**，运行其中的 `TongaLauncher.exe`。可在右下角切换中文，点击 **可用更新** 完成更新后，**关闭启动器**。
3. **安装 Tonga.dll V8**  
   确认游戏和启动器都已完全退出。在文件资源管理器地址栏输入 `%APPDATA%\TONGA`，先将原有的 `Tonga.dll` 备份（如改名为 `Tonga.dll.bak`），再将 [Tonga-Loadout-V8.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.20/Tonga-Loadout-V8.zip) 解压出的 `Tonga.dll` 复制进去。请保留原有备份和 `Profiles` 文件夹。
4. **准备局域网联机工具**  
   双方将同一份 [Longa-BFV-0.2.1.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Longa-BFV-0.2.1.zip) 完整解压到各自的独立文件夹，务必保留 `LongaLAN.exe` 同级的 `engine` 文件夹。

> [!NOTE]
> 第 2 步的「可用更新」会覆盖 `%APPDATA%\TONGA\Tonga.dll`，因此**务必先更新启动器，再替换 V8 的 `Tonga.dll`**。

### 二、房主开房与开启分享

1. 打开分页版 `TongaLauncher.exe`，点击 **启动 TONGA** → **开始游戏**。
2. 进入后选择 **主持游戏**，设置好房间名、地图、模式与规则，点击 **下一张地图** 创建房间。
3. 打开 `LongaLAN.exe`，点击 **开启局域网分享**。待识别到当前房号后，点击 **复制地址和房号** 发给好友，随后正常进图等待。

### 三、好友查房与加入联机

1. 打开分页版 `TongaLauncher.exe`，点击 **启动 TONGA** → **全页服务器**（英文界面为 `ALL SERVERS`），找到房主的房间并点击进入详情页。
2. **以管理员身份**打开 `LongaLAN.exe`：
   - 直接把房主发来的整行信息粘贴到输入框，或点击 **接收广播** 自动发现房主地址后再填入房号；
   - 点击 **核对房间**，确认房名、地图和模式一致。
3. 核对通过后，点击 **启用本局内网路由**，等待状态显示内网路由就绪。
4. 回到启动器里的房主房间页面，点击 **开始游戏**，等待游戏加载完成后点击 **连接**。

### 四、结束联机

游戏结束后，请按顺序关闭：**好友先点击「停止内网路由」→ 房主点击「停止分享」→ 最后再关闭 Longa 窗口**。更多局域网排障细节请见 [Longa 使用与排查](docs/Longa.md)。

---

## 使用须知

- **前提环境**：本项目均为非官方修复与工具，使用前需已具备可正常运行的《战地 5》和 Tonga 客户端环境。
- **备份优先**：替换任何文件前请先备份原文件，建议一次只调整一个组件，便于定位问题与回退。
- **留意自动更新**：启动器更新可能会覆写 `Tonga.dll`。如果某次更新后发现武器菜单或本地配装功能失效，重新核对 `Tonga.dll` 的 SHA-256 哈希并在必要时重新替换即可。
- **局域网范围与安全**：Longa BFV 0.2.1 **仅支持同一私有 IPv4 子网内的联机**，请仅在彼此信任的局域网中使用，且双方均需能够正常访问 Tonga 官方房间服务。工具内置的第三方网络组件许可证、声明与对应源码已随发布包完整附带。
- **问题反馈**：提交 Issue 时请写明使用的组件版本、地图、模式与复现步骤。**请勿**在公开页面贴出个人账号、密码、身份文件、完整配置或含敏感信息的原始日志。

---

## 仓库目录结构

```text
.
├── README.md          # 项目首页、组件下载与快速上手指南
├── SHA256SUMS.txt     # 所有官方发布压缩包的 SHA-256 校验清单
├── docs/              # 各组件详细使用说明、修复原理与排障文档
│   ├── Loadout-V8.md  # Tonga.dll V8（主力推荐）
│   ├── Loadout.md     # Tonga.dll V5（轻量旧版）
│   ├── AllPages.md    # 服务器浏览器全页修复
│   └── Longa.md       # Longa 局域网联机工具
└── sources/           # 源码、可复现构建脚本与回归验证记录（面向开发者）
```
