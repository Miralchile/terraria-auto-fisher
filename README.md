# 浮标 · Floatline

Windows 和 macOS 上的《泰拉瑞亚》原版自动钓鱼工具。准备好鱼竿和鱼饵，按一次 `]` 抛竿，指向浮漂按 `[`，之后在同一钓点自动收竿、重抛。无需安装 tModLoader 或 Python。

**升级到 v0.3**　关闭旧版，把新版完整解压到新目录。v0.2 配好的钓鱼键和白名单可以沿用。从 v0.1 升级请先按下方「第一次使用」设置钓鱼键。

| 手动选择模式 | 咬钩时的动作 |
| --- | --- |
| **无声呐** | 检测浮漂附近的持续变化，每次检测到咬钩都收竿，再抛回原方向。 |
| **有声呐** | 读取浮漂上方的中英文提示。连续两次读到同一个白名单名称才收竿，其他渔获留在水里等下一口。 |

![浮标的声呐白名单界面，左侧显示两种模式及快捷键，右侧可按类别选择渔获](docs/whitelist.png)

## 下载

| 系统 | 直接下载 | 打开方式 |
| --- | --- | --- |
| Windows 10 / 11，64 位 | [Windows x64](https://github.com/Miralchile/terraria-auto-fisher/releases/latest/download/Floatline-Windows-x64.zip) | 完整解压，打开文件夹中的 `Floatline.exe`，保留旁边的 `_internal` 目录。 |
| macOS 13 及以上，M 系列芯片 | [Mac Apple Silicon](https://github.com/Miralchile/terraria-auto-fisher/releases/latest/download/Floatline-macOS-arm64.zip) | 解压，将 `Floatline.app` 拖入「应用程序」。 |
| macOS 13 及以上，Intel 芯片 | [Mac Intel](https://github.com/Miralchile/terraria-auto-fisher/releases/latest/download/Floatline-macOS-x86_64.zip) | 解压，将 `Floatline.app` 拖入「应用程序」。 |

[所有版本与校验值](https://github.com/Miralchile/terraria-auto-fisher/releases) · [完整中英文渔获表](floatline/catches.csv)

发行包没有商业代码签名或 Apple 公证。首次打开时系统可能显示来源提示，请核对下载来源和校验值。Mac 用户可参考 [Apple 的应用打开说明](https://support.apple.com/zh-cn/102445)。根据应用提示在「系统设置 → 隐私与安全性」中授予屏幕录制、辅助功能和输入监控权限，随后退出并重新打开浮标。

## 第一次使用

1. **完全退出游戏**。如果从没运行过原版，先打开一次再退出。在浮标中打开「设置钓鱼键」，确认当前方案和文件路径，点 **备份并添加 K**。如果 K 已用于其他操作，可选 L、P 或 O。已有这些键之一用于「使用物品」时，工具会显示该键。
2. 重新打开游戏，进世界、选鱼竿、准备鱼饵，关闭背包和聊天框。鼠标指向水面，**手按一次 K 应抛竿，再按一次应收竿**。如果选择了其他键，用对应的键测试。测试完让鱼线收回。
3. 在浮标里选择模式。选择「有声呐」后，识别模型会在独立进程中加载。这时可以编辑白名单或切回「无声呐」。看到「声呐已就绪」后，在游戏中喝声呐药水，打开「拾取文本」，确认能看到渔获名称。

设置会备份并更新当前方案的 `input profiles.json`，保留原来的鼠标左键、菜单操作和其他方案。要移除浮标加的键，退出游戏后在同一窗口点「撤销添加」。原始备份在同一目录下，文件名以 `.bak` 结尾。程序不会改游戏安装目录、角色或世界存档。

## 开始钓鱼

| 在游戏里操作 | 工具的反应 |
| --- | --- |
| 鱼线已收回，瞄准水面，按下并松开 **`]`** | 记住瞄准点，发送一次钓鱼键。请等浮漂落稳。 |
| 30 秒内把鼠标指向浮漂中心，按一次 **`[`** | 记录浮漂位置，自动把指针移开，开始等鱼。之后每次重抛都会回到原瞄准点。 |
| 再按 **`]`** 或 **`Esc`** | 立即停止。游戏也会收到快捷键，Esc 可能打开背包。 |

**如果已经手动抛出第一竿**，在浮漂中心按 `[`，再按 `]` 就能接管。按 `]` 时的鼠标位置将用作下一次抛竿的瞄准点，和浮漂重合也能启动。为保持落点一致，推荐使用上表中的顺序。

方括号位于英文键盘 P 右边。保持游戏在前台、角色站定，标记完成后让工具控制指针。切出游戏、移动窗口、手动按左键或挪动鼠标超过 6 像素都会停止。更换钓点、移动角色或调整缩放后，请重新开始。

## 怎样判断声呐有没有读到鱼

预览里的黄圈标记当前浮漂，绿框标记识别到的名称。白名单下方保留最近一次识别结果，按 `]` 停止后也能查看。比如使用默认名单时，读到「珍珠木匣」会收竿，读到「鲈鱼」会提示「未勾选，已放过」。想钓鲈鱼，请在「普通鱼」中勾选它。

放过一口后，工具会在水面附近继续找浮漂。连续两帧确认浮漂移到新位置后，识别区域会跟过去，重抛仍使用最初的瞄准点。小幅左右移动不需要重新按 `[`。如果浮漂离开黄圈后一直没有跟上，按 `]` 停止，在浮漂的新位置按 `[`，再按 `]` 接管。

## 选哪些鱼

白名单默认勾选全部宝匣和任务鱼。点击类别可整类全选或清空，也能逐个勾选。搜索会跨类别匹配中文名或英文名，悬停可看英文名和物品 ID。搜索支持部分名称，实际收竿只匹配完整名称。勾选「金枪鱼」不会选中「大黄蜂金枪鱼」。

| 类别 | 数量 | 收录范围 |
| --- | ---: | --- |
| 宝匣 | 26 | 困难模式前后 13 对，包括熔岩、海洋、绿洲等环境宝匣 |
| 任务鱼 | 41 | 渔夫任务鱼，含大黄蜂金枪鱼、甲虫鱼、蝎子鱼等 |
| 普通鱼 | 13 | 鲈鱼、鳟鱼、蜂蜜鱼、牡蛎、虾等非制药常规渔获 |
| 药水鱼 | 15 | 非食物类药水配方用鱼，包括黑檀锦鲤、镜面鱼、装甲洞穴鱼等 |
| 其他渔获 | 33 | 炸弹鱼、掠夺鲨、蛙腿、水母、装饰品和杂物等 |

模式和名单保存在本机。**药效结束、文字模糊或名称不在名单时，有声呐模式会继续等待。** 工具不会代喝药水。想改成每次咬钩都收，请先停止，手动选择「无声呐」。空名单不能启动有声呐模式。

## 常见问题

| 现象 | 检查方法 |
| --- | --- |
| 找不到键位文件 | Windows 通常在「文档」下的 `My Games\Terraria`，macOS 通常在 `~/Library/Application Support/Terraria`。使用重定向文档目录或自定义存档路径时，点「选择文件」指定实际的 `input profiles.json`。 |
| 手按 K 也不能抛竿 | 检查当前控制方案和所选钓鱼键，关闭聊天、菜单、背包，把指针移出界面控件。游戏内重新绑定可能覆盖附加键，退出游戏后重新检查。 |
| 手按 K 有效，按 ] 没有抛竿 | 确认鱼线已收回并使用原版客户端。Windows 下让游戏和浮标均以普通权限启动，切到英文输入，松开 Ctrl、Shift 和 Alt。Mac 上核对权限。看浮标是否显示「等你标记」，该状态只表示已发出按键。 |
| 已抛竿，工具仍在等 | 指向已经落稳的浮漂中心按 `[`。若提示未确认入水，检查鱼饵、画面遮挡和落点，建议使用窗口或无边框模式。 |
| 未确认收竿 | 工具在浮漂或鱼线仍可见时暂停重抛。手动接管的第一竿没有空水面参照，确认时间会稍长。检查钓鱼键是否有效，选择光线稳定、少特效的水面，避开雨、瀑布、其他浮漂和战斗。 |
| 一直显示「等待声呐提示」 | 先看白名单下方的最近结果。「未勾选」表示认出了渔获并按设置放过。没有任何记录时，检查药效、拾取文本和预览里的浮漂位置。 |
| 显示「未可靠匹配」或「仅一次读到」 | 使用简体中文或英文。让渔获名称完整显示在游戏窗口内，避开地图、特效和其他文字遮挡。文字很小时可适当调大游戏缩放并重新标记浮漂。 |
| 显示「声呐启动失败」或「声呐识别超时」 | 保留具体错误信息。检查是否完整解压，关闭占用大量 CPU 的程序后再试。过期的识别结果不会触发收竿。 |

## 工作方式与验证

原版的抛竿与收竿都使用[「使用物品」动作](https://terraria.wiki.gg/wiki/Fishing)。浮标把额外的键加入当前方案的 `Mouse And Keyboard → MouseLeft` 列表。Windows 使用 [SendInput 扫描码](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-keybdinput)，macOS 使用 [Quartz 键盘事件](https://developer.apple.com/documentation/coregraphics/cgevent/init%28keyboardeventsource%3Avirtualkey%3Akeydown%3A%29)。每次按住约 120 毫秒，停止时释放。工具会移动指针，**不会模拟鼠标点击**。

自动抛第一竿前，工具在内存中暂存一帧游戏窗口，标记后仅保留钓点附近画面，用于对比空水面、鱼线与浮漂。手动接管时从标记区域开始观察。OpenCV 跟踪浮漂，并根据[声呐药水](https://terraria.wiki.gg/wiki/Sonar_Potion)渔获文字的蓝色描边定位整行。随包提供的 RapidOCR 在本机读取名称。如果同时出现多个候选名称，或识别结果回来时浮漂已明显移位，工具会放弃本次判断。工具不读取游戏内存，不上传或保存截图。界面的收竿数表示画面判断浮漂已收回的次数，断线、背包已满等情况仍可能没有获得物品。

物品名称按原版电脑版 1.4.6.2 中英文文本核对。分类参考官方 Wiki 的[渔获](https://terraria.wiki.gg/wiki/Fishing_catches)、[宝匣](https://terraria.wiki.gg/wiki/Crates)、[任务鱼](https://terraria.wiki.gg/wiki/Angler/Quests)和[药水鱼配方](https://terraria.wiki.gg/wiki/Potion_fish)。普通鱼和其他渔获是本工具的分组。

[游戏控制说明](https://terraria.wiki.gg/wiki/Game_controls)列出了默认键位。键盘和鼠标都由游戏映射到动作。使用[官方发布的 1.4.6.2 服务端包](https://terraria.org/api/download/pc-dedicated-server/terraria-server-1462.zip)中的共享输入模块做了离线验证。用 `PlayerInput` 加载和保存双键配置，再依次调用 `KeyConfiguration.Processkey` 与 `TriggersSet.CopyInto`。测试中，`Mouse1` 和 `K` 都能设置角色的 `controlUseItem`。鼠标位于界面控件上时，测试中两者均未触发使用物品。

[测试](tests)覆盖同点启动、松键、失焦中止、加载期间切换模式、放过后跟踪浮漂和重抛。[Windows 输入检查](checks/windows_input.py)用独立窗口接收真实系统按键。每个发行包在构建时都会启动[离线自测](floatline/selftest.py)，在子进程中识别合成的「珍珠木匣」「鲈鱼」和「Bass」。另用简中提示截图和钓鱼演示做了离线回放。**尚未在运行中的游戏客户端里验证连续钓鱼。** 建议先在单人世界观察几竿。多人游戏请遵守服务器规则。

<details>
<summary>从源码运行和打包</summary>

使用 Python 3.12。在仓库目录运行以下命令。在 macOS 上，如果系统的 Python 命令是 `python3`，第一行使用 `python3 -m venv .venv`。

```bash
python -m venv .venv
```

Windows PowerShell 执行 `.\.venv\Scripts\Activate.ps1`，macOS 终端执行 `source .venv/bin/activate`，然后运行以下命令。

```bash
python -m pip install -r requirements.txt
python main.py
```

以下命令运行测试并为当前系统打包。生成物在 `dist/`，打包脚本会启动成品执行离线自测。

```bash
python -m unittest discover -s tests -v
python -m pip install pyinstaller==6.19.0
python build.py
```

参见[第三方组件与许可](notices/README.md)。本项目与 Re-Logic 无隶属关系。

</details>
