# Light Translation · 轻译

**轻量、离线、即开即用的游戏内截图翻译器。**

框选游戏画面 → 本地 OCR 识别 → 本地神经网络翻译 → 半透明浮层覆盖在原文位置。
不需要显卡，不依赖 PyTorch / PaddlePaddle，不上传任何截图或文本。

[![CI](https://github.com/your-name/light-translation/actions/workflows/ci.yml/badge.svg)](https://github.com/your-name/light-translation/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/your-name/light-translation)](https://github.com/your-name/light-translation/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-6C8CFF.svg)](LICENSE)

![主界面](docs/images/translate.png)

## 功能

- **主界面 + 后台托盘**：关闭窗口后继续在托盘运行，全局快捷键随时呼出。
- **三种截图方式**：框选区域、全屏、实时翻译（持续监听同一区域）。
- **本地 OCR**：PaddleOCR PP-OCRv5 / PP-OCRv3 ONNX 模型，内置英语、泰语、俄语、
  缅甸语，以及覆盖越南语、菲律宾语、法语、德语、西班牙语等的拉丁语系模型。
- **本地翻译**：NLLB-200 distilled 600M INT8（200 种语言，含泰语 / 俄语 / 缅甸语 /
  越南语 / 菲律宾语 → 中文）。
- **DOTA2 对局模式**：100+ 游戏缩写、英雄/物品官方译名、击杀播报、脏话语气与
  歧义备注，专门处理对局聊天。
- **点击穿透浮层**：译文按原文位置覆盖显示，不挡鼠标；按 `Esc` 或点击任意位置立即关闭
  （按键/点击仍会传给游戏，不抢输入）；默认 6 秒自动隐藏。
- **模型管理器**：按需下载 / 删除模型，支持断点续传、SHA-256 校验、国内镜像回退。
- **贴心的细节**：HiDPI、多显示器、暗色 UI、翻译历史、术语修正、开机自启、复制译文。

## 支持语言

| 能力 | 语言 |
| --- | --- |
| 内置 OCR（开箱即用） | 英语、泰语、俄语、乌克兰语、保加利亚语、缅甸语、越南语、菲律宾语、法语、德语、西班牙语、意大利语、葡萄牙语、荷兰语、波兰语、土耳其语等拉丁语系 |
| 可选 OCR（下载） | 捷克语、瑞典语、丹麦语、挪威语、芬兰语、印尼语、马来语、罗马尼亚语、匈牙利语、韩语、中文、日语、希腊语、阿拉伯语、波斯语、乌尔都语、印地语、泰米尔语、泰卢固语 |
| 翻译目标 | NLLB 支持的 200 种语言，包括中文、英语、日语、韩语、泰语、俄语、缅甸语、越南语、菲律宾语、阿拉伯语等 |

> 源语言“自动检测”目前支持英语、俄语、泰语等常见语种；缅甸语、越南语、菲律宾语请手动选择。

## DOTA2 对局模式

在「翻译」页面把 **模式** 切换为 **DOTA2 对局**，或在「模型」页面点击启用。

这是一个建立在 NLLB 之上的**专用术语/规则配置**，不是另训的神经网络，重点解决通用
NMT 在对局聊天里最容易犯的错：

- 保留 `[所有人]` / `[All]` 频道和 `昵称:` 前缀，只翻译正文；只有昵称的行也保留。
- **100+ 缩写**：`gg` `ggwp` `b` `ss` `np` `tp` `cm` `sb` `rosh` `bkb` `rax`…
- **英雄/物品官方中文**：敌法师、水晶室女、影魔、黑皇杖、跳刀、羊刀……
  这些词会在送入 NLLB 前替换成官方中文，避免“反法师”“厘米”一类误译。
- **击杀播报 / 系统消息**：`A killed B` → `A 击杀了 B`，暂停、掉线、放弃比赛等按播报翻译。
- **脏话不净化**：`cyka` → 婊子，`blyat` → 操，`kys` → 去死；直译模式不经过会“洗白”的 NMT。
- **歧义备注**：`np`、`ss` 会按上下文选一个含义，并在译文下方用黄色小字说明另一种可能。
- **混合语言**：俄语（西里尔字母）会自动按 `ru` 送入 NLLB，西/葡常见词也会自动识别；
  但 OCR 仍然是对整张截图选一个源语言，所以对局聊天建议选 **自动检测** 或本局主要语言。

> 该模式不会改变模型许可；仍然只使用本地 NLLB-200。

## 快速开始

### 方式一：下载发布包（推荐）

1. 打开 [Releases](https://github.com/your-name/light-translation/releases)，下载
   `LightTranslation-x.y.z-win64.zip`。
2. 解压到任意目录（不要放在需要管理员权限的目录）。
3. 双击 `LightTranslation.exe`。
4. 打开「模型」页面，下载 **NLLB-200 完整多语包**（约 651 MB）。
5. 进入游戏，按 `Ctrl+Alt+A` 框选文字区域。

首次启动只有约 43 MB 的 OCR 模型随程序分发；翻译模型因体积较大，按需下载。

### 方式二：从源码运行

```powershell
git clone https://github.com/your-name/light-translation.git
cd light-translation
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m lighttranslation
```

运行测试：

```powershell
pytest
```

打包 exe：

```powershell
.\packaging\build.ps1
# 产物：dist\LightTranslation\LightTranslation.exe 与 dist\LightTranslation-x.y.z-win64.zip
```

详细构建说明见 [docs/build.md](docs/build.md)。

## 使用说明

| 默认快捷键 | 功能 |
| --- | --- |
| `Ctrl+Alt+A` | 框选区域并翻译 |
| `Ctrl+Alt+X` | 翻译鼠标所在的整个屏幕 |
| `Ctrl+Alt+C` | 开启 / 停止实时翻译（持续监听最近一次框选区域） |
| `Ctrl+Alt+S` | 显示主界面 |

- 快捷键可以在「设置」中修改；如果被其他软件占用，程序会提示。
- 托盘菜单提供相同的入口。关闭主窗口默认最小化到托盘，退出请用托盘菜单。
- 实时翻译使用画面差异检测 + 翻译缓存，静态界面不会反复请求模型。
- 浮层默认 **6 秒**后自动隐藏；按 `Esc` 或点击任意位置可立即关闭，按键/点击会继续传给游戏。
  可在「设置 → 浮层显示」中关闭这两种方式或调整时长；托盘菜单可重新显示上一次译文。
- 「设置 → 通用 → 截图后隐藏」默认开启：从主界面发起截图翻译后，主界面不会回到游戏前面，
  需要时按 `Ctrl+Alt+S` 打开。

### 游戏设置建议

- 使用 **无边框窗口 / 窗口化全屏**。独占全屏（Exclusive Fullscreen）下 Windows 截图可能得到黑屏。
- 游戏分辨率与桌面缩放不同不会影响翻译，浮层会自动按 DPI 缩放。
- 本程序不注入游戏进程、不读写游戏内存，但部分反作弊系统对“覆盖层”比较敏感，请自行评估风险。

## 数据目录

默认：

```
C:\Users\<用户名>\AppData\Local\LightTranslation\
```

旧版 `GameLens` 的数据目录会在首次启动时自动改名迁移，已下载的 NLLB 模型无需重新下载。
也可以用环境变量 `LIGHTTRANSLATION_DATA_DIR` 指定其他位置（旧的 `GAMELENS_DATA_DIR`
仍然兼容）。便携模式：在 exe 同目录放 `portable.flag`，数据写到 `.\data\`。

## 为什么算“轻量”

| 方案 | 运行时依赖 | 体积 |
| --- | --- | --- |
| PaddleOCR + PaddlePaddle + PyTorch NMT | Paddle、Torch | 2 GB+ |
| **Light Translation** | ONNX Runtime + CTranslate2 + Qt | 解压后约 343 MB（zip 约 142 MB） |

> 体积主要来自 Qt（53 MB）、OpenCV（86 MB）、CTranslate2（65 MB）、ONNX Runtime（44 MB）
> 与内置 OCR 模型（43 MB）。没有 GPU 依赖，也不需要安装任何深度学习框架。

- OCR 用 ONNX Runtime，翻译用 CTranslate2，均不依赖深度学习框架。
- 翻译模型 INT8 量化，纯 CPU 可跑；600M 模型单句约 0.2–0.8 秒。
- 内置模型直接随程序分发，无需首次联网即可识别英语 / 泰语 / 俄语 / 缅甸语 / 越南语 / 菲律宾语。

## 工作原理

```
全局快捷键 / 托盘
      │
      ▼
mss 截屏（物理像素，HiDPI 映射）
      │
      ▼
PP-OCR DB 检测 ──► 多语言 CTC 识别 ──► 行合并
      │
      ▼
DOTA2 术语层（可选） ──► NLLB-200 (CTranslate2 INT8)
      │
      ▼
Qt 点击穿透浮层 + 主界面译文列表 + 历史记录
```

更多细节见 [docs/architecture.md](docs/architecture.md)。

## 项目结构

```
src/lighttranslation/
  app.py            应用入口、控制器、托盘、单实例
  config.py         JSON 配置
  languages.py      语言注册表 / 脚本检测
  core/             截图、流水线、热键、模型下载、历史
  ocr/              DB 检测 + PP-OCR/缅甸语识别
  translate/        NLLB、DOTA2 术语配置、通用术语修正
  ui/               PySide6 界面、浮层、框选器、托盘
  assets/models/    内置 OCR 模型（Apache-2.0）
tests/              单元测试 + OCR/Dota 集成测试
packaging/          PyInstaller spec、图标、构建脚本
```

## 常见问题

**Q：第一次翻译很慢？**
A：首次使用需要加载 NLLB 模型（约 1–3 秒）和 ONNX 会话；之后常驻内存。

**Q：截图是黑的？**
A：游戏处于独占全屏，或使用了受保护的视频内容。请切换到无边框窗口模式。

**Q：快捷键没反应？**
A：可能被其他程序占用（例如截图 / 输入法 / 直播工具）。到「设置 → 快捷键」换一个组合。
以管理员身份运行的游戏可能屏蔽普通权限程序的全局热键，此时请以管理员身份运行 Light Translation。

**Q：缅甸语 / 越南语识别不准？**
A：缅甸语使用社区 CRNN 模型（8.9 MB），越南语使用拉丁语系模型，对印刷体较好，
对花体 / 小字号游戏 UI 会有误差。可尝试放大 UI 或选对源语言。

**Q：DOTA2 模式为什么不翻译昵称？**
A：昵称和频道前缀会原样保留；只有正文交给术语层与 NLLB。只有昵称、没有正文的行也会保留。

**Q：DOTA2 模式能翻译所有混合语言聊天吗？**
A：俄语（西里尔）和常见西/葡词会自动识别；OCR 仍需为整张截图选一个识别语言，
建议选“自动检测”或本局主要语言。

**Q：翻译质量一般？**
A：这是 6 亿参数的本地模型，适合菜单、任务、物品描述等短文本；长对话建议人工校对。
程序内置游戏术语修正与 DOTA2 术语层，并在「设置 → 翻译」提供 Beam Size。

**Q：Windows 提示“未知发布者”/ 杀毒软件报警？**
A：exe 未做代码签名，SmartScreen 会出现提示；PyInstaller 打包的程序也偶尔被误报。
请仅从本仓库的 Releases 下载，并自行决定是否添加信任。

**Q：会联网吗？**
A：只有点击“下载模型”时才会访问模型托管站。日常截图、识别、翻译全部在本机完成。
程序不包含遥测。

## 许可证

- 程序代码：[MIT](LICENSE)
- OCR 模型：PaddleOCR（Apache-2.0）与 ksithu/myanmar-crnn-ocr（Apache-2.0）
- NLLB-200 模型：**CC-BY-NC-4.0，仅限非商业用途**
- Qt / PySide6：LGPL-3.0（动态链接）

完整第三方声明见 [NOTICE](NOTICE)。如果你要商业使用，请替换为可商用的翻译模型
（例如自建或可商用的 NMT 模型）。

> 本项目仅用于个人学习与语言辅助。请遵守游戏服务条款与当地法律，不要用于作弊、
> 绕过区域限制或其他违反服务条款的用途。

---

## English

**Light Translation** is a lightweight, fully offline Windows screenshot translator
for games.

- Global hotkeys (`Ctrl+Alt+A` region, `Ctrl+Alt+X` full screen, `Ctrl+Alt+C` live mode).
- Local OCR via PaddleOCR ONNX models: English, Thai, Russian, Burmese and Latin
  (Vietnamese, Filipino, French, German, Spanish and more) are bundled.
- Local NMT via NLLB-200 distilled 600M (CTranslate2 INT8, 200 languages).
- **DOTA2 profile**: 100+ in-game abbreviations, official hero/item names,
  kill-feed and pause messages, preserved chat prefixes, profanity kept at its
  original tone, and ambiguity notes for `np` / `ss`.
- Click-through overlay with Esc / click dismissal, tray operation, model manager,
  history, HiDPI support.
- No PyTorch, no PaddlePaddle, no telemetry.

Download the latest `LightTranslation-*-win64.zip` from Releases, extract, run
`LightTranslation.exe`, then install the NLLB pack from the **Models** page.

Build from source with `pip install -e ".[dev]"` and `.\packaging\build.ps1`.
Tests: `pytest`. Architecture: [docs/architecture.md](docs/architecture.md).

License: MIT (code). Models keep their original licenses; NLLB-200 is
CC-BY-NC-4.0 (non-commercial).
