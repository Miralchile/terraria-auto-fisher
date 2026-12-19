# 浮标 · Floatline

在 Windows 和 macOS 上自动收竿、重新抛竿的《泰拉瑞亚》独立桌面工具。手动抛出第一竿，标记一次浮漂，随后就能在同一钓点连续钓鱼。适用于原版桌面客户端，无需安装 tModLoader 或 Python。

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

## 开始钓鱼

1. 在浮标里选择模式。有声呐时先勾选目标，在游戏中喝声呐药水，打开「拾取文本」，确认自己能看到浮漂上方的名称。
2. 切回游戏，备好鱼竿和鱼饵。站定，**手动抛出第一竿**，记住刚才鼠标的瞄准点。等浮漂稳定后，把鼠标指向浮漂中心，按一下 **`[`**。
3. 把鼠标移回刚才的**瞄准点**，和浮漂相距至少 32 像素，按一下 **`]`** 开始。鼠标留在这里，后续每一竿都朝这个方向抛。

再按 **`]`** 或 **`Esc`** 停止。方括号是英文键盘 P 右边的两个键。游戏也会收到按键，Esc 可能同时打开背包。切出游戏、移动窗口或挪动鼠标超过 6 像素都会停止操作。换钓点、移动角色或改变缩放后请重新标记。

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

| 现象 | 处理方法 |
| --- | --- |
| 按键没反应 | 让原版游戏保持在前台，关闭聊天框，确认键位没有被自定义操作占用。Mac 上检查权限并重启工具。 |
| 抛竿后提示找不到浮漂 | 确认有鱼饵、鱼竿仍在手上，落点附近没有遮挡。重新手动抛竿，按 `[` 标记，再回到瞄准点按 `]`。 |
| 有声呐一直没收竿 | 确认药效、拾取文本和名单。使用简体中文或英文，调大游戏界面文字，避开角色拾取提示、地图或鼠标遮挡。 |
| 无声呐误收或漏收 | 选光线稳定的水面，避开雨、瀑布、附近其他浮漂和战斗特效，重新标记。 |

## 工作方式与验证

浮标只在运行时截取钓点附近的小块画面，用 OpenCV 判断浮漂变化，用随包附带的 RapidOCR 模型本地识别声呐文字。点击前再次确认前台游戏窗口和鼠标位置。工具不会读取游戏内存、修改游戏文件、上传画面或保存截图。界面计数代表发出的收竿操作，实际渔获受断线、鱼饵和背包空间影响。

物品名称按原版电脑版 1.4.6.2 中英文文本核对。分类参考官方 Wiki 的[渔获](https://terraria.wiki.gg/wiki/Fishing_catches)、[宝匣](https://terraria.wiki.gg/wiki/Crates)、[任务鱼](https://terraria.wiki.gg/wiki/Angler/Quests)和[药水鱼配方](https://terraria.wiki.gg/wiki/Potion_fish)。普通鱼和其他渔获是本工具的分组。

已做离线画面回放、模拟点击和文字识别测试，尚未在实际游戏客户端中完成连续钓鱼验证。建议先在单人世界观察几竿。多人游戏请遵守服务器规则。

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
