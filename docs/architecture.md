# 架构说明

## 总览

Light Translation 是一个单进程 Qt 应用，重计算全部在后台线程中完成。界面、OCR、翻译、
模型下载相互解耦，核心模块不依赖 Qt，方便测试与复用。

```
┌──────────────────────────────────────────────────────────────┐
│ QApplication (主线程)                                        │
│  MainWindow ─ TranslatePage / ModelsPage / SettingsPage ...  │
│  TranslationOverlay（点击穿透、置顶、排除截图）               │
│  QSystemTrayIcon / HotkeyManager（Win32 RegisterHotKey）      │
└───────────────┬──────────────────────────────┬───────────────┘
                │ TranslateWorker (QThread)    │ DownloadWorker
                ▼                              ▼
      TranslationPipeline                urllib + resume
      ├── OcrEngine                      └── 模型目录/校验
      │   ├── DbDetector (ONNX)
      │   └── PaddleRecognizer / MyanmarRecognizer
      └── TranslationService
          ├── NllbTranslator (CTranslate2)
          └── OpusTranslator (CTranslate2)
```

## 截图与 DPI

- 进程启动时调用 `SetProcessDpiAwarenessContext(PER_MONITOR_AWARE_V2)`，
  因此 Win32 / mss 拿到的都是**物理像素**，而 Qt 使用**逻辑像素**。
- 框选器在鼠标所在屏幕全屏显示，选区是逻辑坐标；提交时乘 `devicePixelRatio`
  并加上 `GetMonitorInfo` 返回的物理原点，得到 mss 可用的绝对矩形。
- 浮层窗口的逻辑几何 = 屏幕逻辑原点 + (物理坐标 − 屏幕物理原点) / DPR；
  `paintEvent` 中 `painter.scale(1/dpr)` 后直接用截图内的物理像素坐标绘制。
- 浮层调用 `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)`，避免被下一次截图拍到
  （Windows 10 2004+；旧系统退化为无保护）。
- 浮层显示期间，`DismissWatcher` 安装 `WH_KEYBOARD_LL` / `WH_MOUSE_LL` 低级钩子：
  按 Esc 或鼠标点击时关闭浮层，但**不吞掉**输入（`CallNextHookEx` 继续传递），
  因此游戏仍能收到 Esc / 点击。钩子只在浮层可见时存在，命中一次即卸载。
  若系统禁止安装钩子，自动隐藏（默认 6 秒）仍然生效。

## 截图流程

1. 全局热键触发 → 隐藏主窗口 → 打开 `RegionSelector`（或直接使用鼠标所在显示器）。
2. 选区确认后等待 `hide_delay_ms`（默认 80 ms），让框选器从屏幕上消失。
3. `ScreenCapture.grab()`（mss）得到 BGR ndarray。
4. `TranslateWorker` 在线程中执行 `TranslationPipeline.run()`。
5. 结果回到主线程：更新主窗口、写入历史、调用 `Overlay.present()`。
6. 主窗口若原本可见，在截图完成后立即恢复。

## OCR

### 检测

`DbDetector` 使用 PP-OCRv3 mobile det ONNX：

1. 长边缩放到 `max_side`（默认 1280），并补齐到 32 的倍数；
2. ImageNet 均值方差归一化，BGR、CHW；
3. 概率图阈值 + `findContours` + `minAreaRect`；
4. 按 DB 论文的 unclip 偏移扩张旋转矩形，得到最终四边形；
5. 低阈值重试一次，适配低对比度游戏 UI。

### 识别

每个四边形做透视裁剪，竖排文本旋转 90°。识别器分两类：

- **PP-OCR CTC**：英文 / 泰语 / 东斯拉夫 / 拉丁等。高度 48，`(x/255-0.5)/0.5`
  归一化，批量按宽度分桶、零填充。字符表 = 字典 + 尾随空格；模型输出通常已带
  softmax，解码前会检测并避免二次 softmax。
- **缅甸语 CRNN**：8.9 MB INT8 模型，输入 1×32×W 灰度。训练数据是扫描件
  （深色文字 + 浅色背景），因此推理前会估计背景色并反色、Otsu 二值化、
  按墨迹紧裁，再把宽度拉伸为 2 倍。字符表由模型训练脚本的字符集排序重建，
  blank 索引 22。

识别结果按垂直重叠 + 水平间距聚类成“行”；拉丁 / 西里尔文按词间距补空格，
中文 / 泰文 / 缅甸文不补空格。行级文本送翻译，避免逐词翻译丢失上下文。

### 自动语言

“自动检测”会用所有已安装的识别器各识别一遍，再用轻量启发式打分：
目标文字脚本占比 + 拉丁/西里尔词形合理性（元音比例、连续辅音）。
缅甸语 CRNN 对任何密集文字都很自信，容易误判，因此不参与自动模式。

## 翻译

`TranslationService` 目前只使用已测试的 NLLB-200：

- 源 token 前加 FLORES-200 语言标记，`target_prefix` 指定目标语言，
  `tokenizers.Tokenizer` 编解码，`translate_batch` 一次处理多行。
- 模型在第一次翻译时加载并常驻；`engine` 配置项预留给未来的本地引擎。
- 行级 LRU 缓存（`translate_cached`）供实时模式使用；命中时重排序到队尾。
  缓存键包含翻译模式，切换通用 / DOTA2 不会串用旧结果。
- 术语后处理：仅当源句包含对应英文术语时，修正 NLLB 的常见 UI 误译
  （Health→生命值、Mana→法力值等）。

### DOTA2 对局模式

`translate/dota.py` 是一个建立在 NLLB 之上的**术语/规则层**，不是独立训练的模型：

1. `_split_prefix` 拆出 `[All]` / `[所有人]` 频道和 `昵称:` 前缀，只翻译正文。
2. 击杀播报、暂停、掉线、放弃比赛先用正则转成中文播报。
3. `_replace_terms` 用 100+ 条术语表（最长优先、词边界匹配）把缩写、英雄、物品
   替换成官方中文，例如 `cm missing` → `水晶室女 敌人不见了`，`bkb` → `黑皇杖`。
   纯术语行不再调用 NMT。
4. 剩余自然语言按行判断语言（西里尔→`ru`，常见西/葡词→`es`/`pt`，否则用配置），
   以中文专名混排送入 NLLB；`translate_mixed` 允许同一批次每行使用不同源语言。
5. 歧义缩写 `np` / `ss` 的选择写进每行 `note`，主界面译文下方用黄色小字展示。
6. 脏话（`cyka`、`blyat`、`kys`）走直接映射，不经过会“净化”的 NMT 输出。

## 实时翻译

`LiveWorker` 在独立线程中循环：

1. 按 `interval_ms` 截图同一区域；
2. 缩略成 96×54 灰度图，与上一帧求平均绝对差；低于阈值直接跳过；
3. 变化明显时跑完整流水线（OCR + 带缓存的翻译）；
4. 仅当识别文本签名变化时才推送浮层更新，避免闪烁与重复历史记录。

## 模型管理

`core/catalog.py` 以数据类描述每个模型包（文件、仓库、SHA-256、许可）。
`core/models.py` 负责：

- `hf-mirror.com` 优先、`huggingface.co` 回退；
- HTTP Range 断点续传（`.part` 文件）；
- 大小 / SHA-256 校验；
- 进度回调（下载线程 → Qt 信号 → 进度条）；
- 安装标记 `installed.json` 与删除。

内置 OCR 模型位于 `src/lighttranslation/assets/models/ocr`，随 PyInstaller 打包；
可选模型下载到 `%LOCALAPPDATA%\LightTranslation\models`。便携模式：在 exe 同目录放
`portable.flag`，数据目录变为 `./data`。升级自旧版时会自动把
`%LOCALAPPDATA%\GameLens` 改名为 `LightTranslation`，保留已下载模型。

## 线程与生命周期

- Qt 主线程只做 UI；OCR / 翻译在 `TranslateWorker`，实时在 `LiveWorker`，
  下载在 `DownloadWorker`。
- `TranslationPipeline` 内部模型常驻；同一时间只允许一个翻译任务（`_busy`）。
- 关闭窗口默认隐藏到托盘；`quit()` 会停止实时线程、注销热键、关闭 mss。
- 单实例通过 `QLocalServer` 实现；在禁止命名管道的沙箱中自动退化为允许多实例。
