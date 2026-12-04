# 从源码构建

## 环境

- Windows 10 / 11 x64
- Python 3.10 – 3.12（推荐 3.12）
- 约 1 GB 磁盘空间（依赖 + 构建缓存）
- 无需 GPU、无需 CUDA、无需 Visual Studio

## 安装依赖

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

> 国内网络可使用镜像：`pip install -e ".[dev]" -i https://mirrors.aliyun.com/pypi/simple/`
>
> 运行时不需要 `torch` / `paddlepaddle`，安装体积约 500 MB。

## 运行

```powershell
python -m lighttranslation
# 或
.\packaging\run.ps1
```

首次运行没有翻译模型，打开「模型」页面下载 NLLB；内置 OCR 模型可以直接测试
英文 / 泰文 / 俄文 / 缅甸文识别。

## 测试

```powershell
pytest -q
python -m lighttranslation --self-test
```

`--self-test` 会生成一张合成截图，执行真实 OCR（以及已安装时的翻译），
结果为 0 表示核心链路正常。窗口版 exe 没有控制台，自检结果同时写入
`%LOCALAPPDATA%\LightTranslation\self-test.log`。

## 打包 exe

```powershell
.\packaging\build.ps1            # 跑测试 + PyInstaller + zip
.\packaging\build.ps1 -SkipTests # 跳过测试
```

产物：

```
dist\LightTranslation\LightTranslation.exe
dist\LightTranslation-x.y.z-win64.zip
```

也可以直接调用 PyInstaller：

```powershell
$env:PYTHONPATH = "src"
pyinstaller --noconfirm --clean packaging\lighttranslation.spec
```

## 打包细节

- 采用 **onedir** 而非 onefile：启动更快，避免每次解压 343 MB 到临时目录，
  也减少杀毒软件误报。完整目录约 343 MB，zip 约 142 MB。
- Qt 只保留 QtCore / QtGui / QtWidgets / QtNetwork，`QtQml`、`QtQuick`、
  `QtWebEngine` 等全部排除，减小体积。
- 不启用 UPX：压缩后的 exe 更容易被反作弊 / 杀毒软件误判。
- 模型通过 `datas` 打包到 `_internal/lighttranslation/assets/models`，
  运行时由 `paths.resource_dir()` 定位。
- 版本信息与图标在 `packaging/version_info.txt`、`src/lighttranslation/assets/icons/app.ico`。
  图标可用 `python packaging/make_icon.py` 重新生成。

## 常见构建问题

**`ModuleNotFoundError: lighttranslation`**
在仓库根目录执行，或设置 `$env:PYTHONPATH = "src"`。

**PyInstaller 找不到 `ctranslate2`**
确认 `pip show ctranslate2` 正常，并保留 spec 中的 `collect_dynamic_libs("ctranslate2")`。

**启动后提示缺少 DLL / 闪退**
查看 `%LOCALAPPDATA%\LightTranslation\logs\lighttranslation.log`，或先用 `dist\LightTranslation\LightTranslation.exe --debug`
从命令行启动。部分精简版 Windows 需要安装 [VC++ 运行库](https://aka.ms/vs/17/release/vc_redist.x64.exe)。

**体积过大**
`dist\LightTranslation\_internal` 中占比最大的是 PySide6、onnxruntime、ctranslate2 和 OpenCV，
这是 CPU 推理与 Qt 界面的必要成本。可通过在 spec 中继续排除未用到的 Qt 模块来微调。

## CI

`.github/workflows/ci.yml` 会在 Windows runner 上执行测试、源码自检、打包和 exe 自检，
并上传 zip 构建产物；`.github/workflows/release.yml` 在推送 `v*` 标签时创建 GitHub Release。

## 发布前检查清单

- [ ] `pytest -q` 全绿
- [ ] `python -m lighttranslation --self-test` 返回 0
- [ ] exe 可启动，托盘 / 快捷键 / 框选 / 浮层正常
- [ ] 模型下载、断点续传、删除可用
- [ ] README 中的版本号与 `src/lighttranslation/__init__.py` 一致
- [ ] NOTICE / README 中的模型许可说明未过期
