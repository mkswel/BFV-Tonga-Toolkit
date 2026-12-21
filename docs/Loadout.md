# Tonga.dll V5 · 部署菜单武器与配件列表修复（轻量旧版）

> [!NOTE]
> 最新版 **[Tonga.dll V9](Admin-V9.md)** 与稳定版 **[Tonga.dll V8](Loadout-V8.md)** 均已完整包含 V5 的全部菜单修复，并新增本地配装保存、突破模式兵力、房间规则及房主管理修复。绝大多数玩家请直接使用新版；仅当你只需要最精简的部署菜单修复时，再选用本版本。

- **下载地址**：[Tonga-Loadout-V5.zip](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/download/v2026.12.18/Tonga-Loadout-V5.zip)（[v2026.12.18 发布页](https://github.com/mkswel/BFV-Tonga-Toolkit/releases/tag/v2026.12.18)）

---

## 解决的问题

在地图部署界面点击「替换武器」或「自定义 → 瞄具」时，原生装备列表整页空白；偶尔武器列表会短暂恢复，但配件仍为空，换图后又全部消失。

V5 直接修复这两个原生页面的失败回调处理，完全沿用游戏原有的界面、物品判断与选择方式，不新增外置菜单，也不修改库存或解锁状态。

---

## 安装、核验与回退

1. **完全退出**《战地 5》和 Tonga 启动器。
2. 在文件资源管理器地址栏输入 `%APPDATA%\TONGA` 并回车（如使用独立测试环境，请确认启动器实际读取的配置目录）。
3. 备份现有的 `Tonga.dll`（例如重命名为 `Tonga.dll.bak`），保留可回退的原版文件。
4. 将压缩包中的 `Tonga.dll` 复制到同一目录。启动器、游戏本体、插件与原有配置均无需改动。
5. 进图后打开原生主武器替换页和瞄具列表，尝试切换装备并在换图后复查。如重启后故障复现，先检查启动器自动更新是否覆盖了 DLL。

### 核对 SHA-256

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath "$env:APPDATA\TONGA\Tonga.dll"
```

| 文件 | SHA-256 |
| --- | --- |
| 适配的原版 `Tonga.dll` | `c6bd9a7ea94fb8bfa1c7dfbb52257fb95c7aa5977c4d4a469b6c648e64444164` |
| 修复版 `Tonga.dll` (V5) | `40f521d5f1acfcb74f525c41b32450eeb7ee63de52bb11fb1921987d663013f8` |
| 发布压缩包 `Tonga-Loadout-V5.zip` | `da8dde847cbd56a98a5c4143d358d822a5ca6112b22b0f982bf73396183011d5` |

> [!WARNING]
> 本文件为非官方、未签名版本，仅针对上述原版 `Tonga.dll` 制作。如果本机原版文件哈希不同，请保留原环境并谨慎测试。回退时退出游戏与启动器，移走修复版并将备份改回 `Tonga.dll` 即可。

---

## 技术原理

1. **问题成因**：  
   《战地 5》在打开主武器替换页（`SoldierWeaponReplaceScreen`）和配件/外观替换页（`SoldierWeaponAppearanceReplaceScreen`）时，会先根据本地人物、兵种、槽位与库存生成候选列表，并经由 `ClientBFUIOfferFilterEntity` 异步发送 `CasablancaSpartaRequestOffersMessage` 请求补充信息。  
   当收到失败消息 `CasablancaSpartaReceiveOffersFailedMessage` 时，原版逻辑会结束监听、清空筛选输出并把空列表发布给 UI——即便本地其实已经筛选出了有效装备（实机采样中，主武器本地候选约 17 条、配件/外观约 35 条，但最终输出全部被清空为 0）。由于两页独立发请求、换图又会重建控件，偶尔会出现只恢复其中一页的现象。

2. **修复机制**：  
   V5 仅拦截上述两个替换页中**已激活、请求 ID 匹配、列表类型与绑定均有效**的失败回调：从当前页面重新获取输入并调用游戏原生本地筛选逻辑；若筛选结果非空且数量合理，便结束该次监听并将结果交给原生控件展示。  
   正常成功响应、过期请求、其他界面以及无有效候选的情况均保持原生行为不变。启动时还会核对游戏代码特征，版本不匹配时自动跳过补丁逻辑。

---

## 适用边界

- V5 **仅修复**部署界面的武器与配件列表空白问题。
- 如需**换房/重启后保留配装**、**突破模式初始兵力倍率**、**房间规则同步**或**房主换边/踢人机修复**，请升级至 [Tonga.dll V9](Admin-V9.md)（或稳定版 [V8](Loadout-V8.md)）。
- 主菜单离线功能不在 V5 修复范围内。
