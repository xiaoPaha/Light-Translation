# 模型说明

GameLens 的模型分三类：**内置 OCR**、**可选 OCR**、**翻译模型**。
所有推理都在 CPU 上运行，通过 ONNX Runtime（OCR）与 CTranslate2（翻译）完成。

## 内置 OCR（随程序分发）

| 模型 | 语言 | 文件 | 体积 | 许可 |
| --- | --- | --- | --- | --- |
| PP-OCRv3 mobile det | 通用检测 | `det/ppocr_v3_det.onnx` | 2.4 MB | Apache-2.0 |
| PP-OCRv5 mobile rec | 英语 | `rec/english/model.onnx` + `dict.txt` | 7.8 MB | Apache-2.0 |
| PP-OCRv5 mobile rec | 泰语（含英文混排） | `rec/thai/model.onnx` + `dict.txt` | 7.9 MB | Apache-2.0 |
| PP-OCRv5 mobile rec | 俄语 / 乌克兰语 / 白俄罗斯语 / 保加利亚语 | `rec/eslav/model.onnx` + `dict.txt` | 7.9 MB | Apache-2.0 |
| Myanmar CRNN | 缅甸语 | `rec/myanmar/model.onnx` | 8.9 MB | Apache-2.0 |

来源：

- OCR 模型由 [monkt/paddleocr-onnx](https://huggingface.co/monkt/paddleocr-onnx)
  从 PaddleOCR 官方模型转换而来。
- 缅甸语模型来自 [ksithu/myanmar-crnn-ocr](https://huggingface.co/ksithu/myanmar-crnn-ocr)，
  字符集与预处理参考其 `mmpdfkit` 实现。

## 可选 OCR（在「模型」页面下载）

| 语言组 | 语言 | 体积 | 备注 |
| --- | --- | --- | --- |
| Latin | 法语、德语、西班牙语、意大利语、葡萄牙语、荷兰语、波兰语、捷克语、瑞典语、丹麦语、挪威语、芬兰语、土耳其语、越南语、印尼语、马来语、菲律宾语、罗马尼亚语、匈牙利语、斯瓦希里语、南非荷兰语、乌兹别克语、冰岛语 | 7.5 MB | 与英文模型同结构 |
| Korean | 韩语 | 13 MB | PP-OCRv5 |
| Chinese | 中文、日语 | 81 MB | PP-OCRv5，含假名 |
| Greek | 希腊语 | 7.4 MB | PP-OCRv5 |
| Arabic | 阿拉伯语、波斯语、乌尔都语 | 8.6 MB | PP-OCRv3 |
| Hindi | 印地语 | 8.6 MB | PP-OCRv3 |
| Tamil | 泰米尔语 | 8.6 MB | PP-OCRv3 |
| Telugu | 泰卢固语 | 8.6 MB | PP-OCRv3 |

下载地址为 Hugging Face 仓库 `monkt/paddleocr-onnx` 的 `languages/<组>/` 目录。

## 翻译模型

| ID | 模型 | 覆盖 | 体积 | 许可 | 默认 |
| --- | --- | --- | --- | --- | --- |
| `nllb-600m-int8` | NLLB-200 distilled 600M，INT8 CTranslate2 | 200 种语言，任意语言对 | ~651 MB | **CC-BY-NC-4.0** | 推荐 |
| `opus-en-zh` | OPUS-MT en→zh，CTranslate2 | 英语→中文 | ~160 MB | CC-BY-4.0 | 可选（实验性） |
| `opus-zh-en` | OPUS-MT zh→en，CTranslate2 | 中文→英语 | ~160 MB | CC-BY-4.0 | 可选（实验性） |

NLLB 使用 FLORES-200 语言代码（如 `eng_Latn`、`zho_Hans`、`tha_Thai`、`rus_Cyrl`、
`mya_Mymr`），代码映射见 `src/gamelens/languages.py`。

> **许可提醒**：NLLB-200 是 CC-BY-NC-4.0，仅限非商业用途。GameLens 代码是 MIT，
> 但如果你要商业分发，请仅使用可商用的 OPUS-MT 模型或替换成自建模型。

## 模型存放位置

```
%LOCALAPPDATA%\GameLens\
  config.json
  history.jsonl
  logs\
  models\
    ocr\rec\<pack>\model.onnx, dict.txt
    translation\<pack>\...
```

内置 OCR 模型在安装目录的 `_internal/gamelens/assets/models/ocr`（PyInstaller onedir）。

便携模式：在 `GameLens.exe` 同目录创建空文件 `portable.flag`，数据会写到 exe 旁边的
`data\` 目录。

## 手动安装 / 离线部署

1. 在任意有网络的机器下载模型文件（见上表仓库路径）。
2. 按上表目录结构放到 `%LOCALAPPDATA%\GameLens\models\...`。
3. 重启 GameLens，模型页会显示“已安装”。

也可以设置环境变量 `GAMELENS_DATA_DIR` 指向自定义数据目录。

## 添加新语言

1. 在 `src/gamelens/languages.py` 的 `LANGUAGES` 中新增 `Language`（code、名称、
   NLLB 代码、脚本、OCR 模型组）。
2. 如果使用新的 OCR 模型组，在 `src/gamelens/core/catalog.py` 的 `OCR_OPTIONAL`
   中添加模型包，并在 `_OCR_REMOTE` 中配置远程路径。
3. 若脚本没有空格，确认 `SCRIPT_*` 与 `SPACED_SCRIPTS` 设置正确。
4. 运行 `pytest` 与 `python -m gamelens --self-test`。

## 校验和

`core/catalog.py` 中 NLLB 的每个文件都记录了 SHA-256，下载后会校验。
可选 OCR 与 OPUS 包当前只校验文件大小；如需校验，可在下载后计算哈希并填入
`ModelFile.sha256`。
