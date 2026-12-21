# BFV-Tonga-Toolkit

《战地 5》（Battlefield V）Tonga 联机修复包与私网联机工具合集（Windows x64）。  
各组件相互独立，可按需单独下载，也可按下方教程组合使用。

> [!TIP]
> **普通玩家请直接下载下方表格中的发布包（位于 [Releases](https://github.com/mkswel/BFV-Tonga-Toolkit/releases)）**；GitHub 页面自动生成的 `Source code` 压缩包不包含已编译好的 EXE / DLL 文件。

---

## 组件一览与下载（最新版）

| 组件 | 解决的问题 | 下载 | 详细说明 | 当前状态 |
| --- | --- | --- | --- | --- |
| **Tonga.dll V9** | 武器/配件列表空白、换房或重启配装丢失、突破兵力与房间规则修复，并新增房主换边无反应与踢人机闪退修复 | [Tonga-Admin-V9.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Tonga-Admin-V9.zip) | [安装、验证与回退](docs/Admin-V9.md) | 房主管理测试版（含既有完整修复，换边与踢人机待更多实测） |
| **Tonga-AllPages 1.0** | 服务器列表只显示第 1 页（最多 100 条），排在后面的房间搜不到 | [Tonga-AllPages-1.0.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-AllPages-1.0.zip) | [使用与原理](docs/AllPages.md) | 可用（已修复分页显示不全问题） |
| **Longa BFV 0.2.4** | 私网/跨子网内能搜到好友房间但加入失败或掉线；支持已有双向路由的跨子网、PPP `/32` 网卡与房主分阶段日志 | [Longa-BFV-0.2.4.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Longa-BFV-0.2.4.zip) | [私网联机与排查](docs/Longa-0.2.4.md) | 双方同版，跨子网实机验证完成 |
| **Tonga-Bots 部署包** | 一键安装或更新 Tonga-Bots 人机插件 | [Tonga-Bots-Deploy.7z](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-Bots-Deploy.7z) | [B 站原教程（DmTomHL）](https://www.bilibili.com/video/BV1uJCCzhEUK/) | 原样收录（内附原版启动器） |

- **更多入口**：[全部发行版本（含历史版本）](https://github.com/mkswel/BFV-Tonga-Toolkit/releases) · [下载包 SHA-256 校验值](SHA256SUMS.txt) · [源码与可复现构建](sources/README.md)

---

## 快速上手：从零开始与好友私网联机

下面是从零配置环境、房主开房并与私网好友联机的完整步骤。如仅需单独修复某一项问题，请直接点上方表格对应的详细说明。

> [!IMPORTANT]
> **联机前提**：房主与好友均需使用 **Longa BFV 0.2.4**，且两台电脑之间**已有双向私网路由**、双方都能访问 Tonga 官方房间服务。同一普通子网可使用广播自动发现；跨子网或 PPP（`/31`、`/32`）网卡请手填地址与房号。

### 一、双方准备工作（房主与好友均需操作）

1. **安装或更新人机插件（可选）**  
   如果打算加 AI 机器人同玩，先下载并运行 [Tonga-Bots-Deploy.7z](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-Bots-Deploy.7z) 中的一键部署脚本。
2. **解压并更新全页启动器**  
   将 [Tonga-AllPages-1.0.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-AllPages-1.0.zip) 解压到**独立文件夹**，运行其中的 `TongaLauncher.exe`。可在右下角切换中文，点击 **可用更新** 完成更新后，**关闭启动器**。
3. **安装 Tonga.dll V9**  
   确认游戏和启动器都已完全退出。在文件资源管理器地址栏输入 `%APPDATA%\TONGA`，先将原有的 `Tonga.dll` 备份（如改名为 `Tonga.dll.bak`），再将 [Tonga-Admin-V9.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Tonga-Admin-V9.zip) 解压出的 `Tonga.dll` 复制进去。请保留原有备份和 `Profiles` 文件夹。
4. **准备私网联机工具（Longa 0.2.4）**  
   双方完整解压 [Longa-BFV-0.2.4.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.21/Longa-BFV-0.2.4.zip)，使用 `release` 目录下的 `LongaLAN.exe`，务必保留同级的 `engine` 文件夹。

> [!NOTE]
> 第 2 步的「可用更新」可能会覆盖 `%APPDATA%\TONGA\Tonga.dll`，因此**务必先更新启动器，再替换 `Tonga.dll`**。

### 二、房主开房与开启分享

1. 打开分页版 `TongaLauncher.exe`，确认已**关闭 Tonga 内置代理/中继**，点击 **启动 TONGA** → **开始游戏**。
2. 进入后选择 **主持游戏**，设置房间名、地图、模式与规则，点击 **下一张地图** 创建房间并进图等待。
3. 打开 `release\LongaLAN.exe`，选择好友可达的私网网卡，点击 **开启私网分享**。待状态显示「分享中」并识别到房号后，点击 **复制地址和房号** 发给好友。
4. 可点击 **查看房主日志** 实时跟踪好友联机进度（窗口和日志文件包含来源 IP；公开反馈时请使用 **复制排查摘要** 自动隐藏地址）。

### 三、好友查房与加入联机

1. 先通过分页版 `TongaLauncher.exe` 点击 **启动 TONGA** 启动《战地 5》并留在大厅（可在 **全页服务器** / `ALL SERVERS` 中找到房主房间备用）。
2. **以管理员身份**打开 `release\LongaLAN.exe`，选择实际通往房主的网卡：
   - 粘贴房主发来的整行地址和房号（同一普通子网也可点击 **接收广播** 后再填房号）；
   - 点击 **核对房间**，确认房号、房名、地图和模式一致。
3. 核对无误后，点击 **启用本局内网路由**，等待状态提示「内网路由就绪」。
4. 回到 Tonga 官方服务器列表点击加入同一房间（也可点击 **复制房号链接** 后按 `Win + R` 粘贴回车）。房主可在日志中确认服务器是否已接纳玩家并加载地图。

### 四、结束联机

游戏结束后，请按顺序关闭：**好友先点击「停止内网路由」→ 房主点击「停止分享」→ 最后再关闭 Longa 窗口**。详细排障与房主日志对照表请见 [Longa 0.2.4 私网联机与排查](docs/Longa-0.2.4.md)。

---

## 使用须知

- **前提环境**：本项目均为非官方修复与工具，使用前需已具备可正常运行的《战地 5》和 Tonga 客户端环境。
- **备份优先**：替换任何文件前请先备份原文件，建议一次只调整一个组件，便于定位问题与回退。
- **留意自动更新**：启动器更新可能会覆写 `Tonga.dll`。若更新后发现菜单、配装或房主功能失效，核对 `Tonga.dll` 的 SHA-256 并重新替换即可。
- **私网安全**：Longa 仅应在彼此信任的私网中使用，不会打通被物理或防火墙隔离的网络；房主可按好友来源限制 `TCP/UDP 25000` 和游戏 `UDP 25200` 的访问。第三方网络组件的许可证、声明与对应源码已随发布包完整附带。
- **问题反馈**：提交 Issue 时请写明组件版本、地图、模式与复现步骤。**请勿**在公开页面贴出个人账号、密码、身份文件、完整配置或含真实 IP 的原始日志。

---

## 仓库目录结构

```text
.
├── README.md            # 项目首页、最新版下载与快速上手指南
├── SHA256SUMS.txt       # 所有发布压缩包的 SHA-256 校验清单
├── docs/                # 组件详细使用说明、修复原理与排障文档
│   ├── Admin-V9.md      # Tonga.dll V9（最新：菜单、配装、规则与房主管理）
│   ├── Longa-0.2.4.md   # Longa BFV 0.2.4（最新：私网跨子网联机与房主日志）
│   └── AllPages.md      # Tonga-AllPages 1.0（服务器浏览器全页修复）
└── sources/             # 源码、可复现构建脚本与回归验证记录（面向开发者）
```
