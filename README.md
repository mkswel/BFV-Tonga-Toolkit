# Tonga-fix-2026

用于修复《战地 5》Tonga 一些已知bug的四个独立下载包，适用于 Windows x64。按需要选择即可。每个压缩包都带中文说明。

| 遇到的问题 | 下载 | 当前进度 |
| --- | --- | --- |
| 部署时主武器、瞄具等替换列表空白 | [Tonga.dll V5](https://github.com/mkswel/Tonga-fix-2026/releases/download/v2026.12.18/Tonga-Loadout-V5.zip) · [安装与排查](docs/Loadout.md) | 修复了已知的武器、配件菜单的消失问题 |
| 房间已上线，刷新或搜索却找不到排在后面的房间 | [Tonga-AllPages 1.0](https://github.com/mkswel/Tonga-fix-2026/releases/download/v2026.12.18/Tonga-AllPages-1.0.zip) · [操作与原理](docs/AllPages.md) | 修复了已知的房间展示不全、有时可能搜不到房间的问题 |
| 同一局域网内能查到房间，加入时失败或掉线 | [Longa BFV 0.2.1](https://github.com/mkswel/Tonga-fix-2026/releases/download/v2026.12.18/Longa-BFV-0.2.1.zip) · [双机使用方法](docs/Longa.md) | **实验版**局域网联机功能实现  |
| 安装或更新人机插件 | [Tonga-Bots-Deploy.7z](https://github.com/mkswel/Tonga-fix-2026/releases/download/v2026.12.18/Tonga-Bots-Deploy.7z) | 由 [DmTomHL](https://www.bilibili.com/video/BV1uJCCzhEUK/?spm_id_from=333.337.search-card.all.click&vd_source=7799e37e8de82099a15245a373aac5ae) 提供的部署脚本整合包，原样收录 |

[全部发布文件](https://github.com/mkswel/Tonga-fix-2026/releases/tag/v2026.12.18) · [四个下载包的 SHA-256 校验值](SHA256SUMS.txt)

## 人机插件安装与更新

完整解压 `Tonga-Bots-Deploy.7z`，阅读包内 `README.txt`，退出游戏并备份已有插件设置。首次安装运行 `一键部署_Tonga-Bots.bat`，更新运行 `一键更新_Tonga-Bots.bat`。有多个游戏目录时核对所选位置。在线更新获取的 [Tonga-Bots](https://github.com/MarneBF/Tonga-Bots) 可能比内置版本新。已检查压缩包能完整读取，未运行第三方脚本。
来自b站网友DM_TomHE的链接。官方仓库地址：https://github.com/MarneBF/Tonga-Bots
注：这个压缩包内附带的是原版启动器，如果遇到未搜到房间的bug时请使用单独下载的 Tonga-AllPages-1.0。

## 仍待解决

1. **部分模式的兵力设置无效。** 主持突破模式等对局时，房间内设置的票数与进图后的实际兵力不一致。已观察到征服模式可以按设置生效。
2. **重启后人物与配装恢复默认。** 武器专长、配件选择和人物配置可能丢失，等级仍保留。V5 解决了列表显示问题，尚未解决跨次启动保存。

## 安装前请读

- 这些是非官方版本。需要已有可用的 BFV 和 Tonga 环境。先核对版本并备份原文件，建议一次只更换一个组件。
- 发布包位于 **Releases**。GitHub 自动生成的 Source code 压缩包只包含仓库文档和校验清单。
- 装备修复和分页启动器分别验证。两者组合使用时请留意启动器自动更新，更新后可重新核对 DLL 的哈希。
- Longa 需要双方能访问房间服务，仅在可信、获准使用的局域网中运行。第三方网络组件的许可证、声明与对应源码随包提供。
- 如需反馈，请说明使用的版本、地图、模式和复现步骤。请勿公开配置、身份文件、密码或含个人信息的原始日志。
