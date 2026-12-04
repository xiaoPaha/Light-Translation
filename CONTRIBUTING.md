# Contributing to Light Translation

Thanks for helping! This project is a small, dependency-light Windows desktop app, so
please keep changes focused and testable.

## Development setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest -q
python -m lighttranslation
```

- Python 3.10+; Windows is the primary target (global hotkeys / mss / DWM).
- Please keep the core (`lighttranslation.core`, `lighttranslation.ocr`, `lighttranslation.translate`)
  free of Qt imports so it stays unit-testable.
- UI strings are Simplified Chinese; code, comments and docs are English/Chinese mixed.

## Pull requests

1. Fork, create a feature branch.
2. Add or update tests for behavior changes.
3. Run `pytest -q` and `python -m lighttranslation --self-test`.
4. If you touch packaging, run `.\packaging\build.ps1` and launch the built exe.
5. Describe user-visible changes and model/license impacts in the PR.

## Adding a language

See [docs/models.md](docs/models.md#添加新语言). A language needs:

- an entry in `src/lighttranslation/languages.py`
- an OCR pack in `src/lighttranslation/core/catalog.py` (bundled or downloadable)
- a NLLB FLORES-200 code
- tests for spacing / script handling if the script is new

## Models and licensing

- Do not commit translation models or any model above ~20 MB without prior discussion.
- Bundled OCR models are Apache-2.0. NLLB-200 is CC-BY-NC-4.0 (non-commercial);
  never relicense it as MIT or include it in a commercial bundle.
- Update `NOTICE` when adding a model.

## Reporting bugs

Please include:

- Windows version and display scaling
- Game name / mode (windowed, borderless, exclusive fullscreen)
- Whether the region hotkey, OCR, or translation failed
- `%LOCALAPPDATA%\LightTranslation\logs\lighttranslation.log`
- A screenshot of the source text if possible (avoid personal information)

## Code style

- Type hints for public functions.
- Keep modules under ~500 lines where practical.
- Use `logging` instead of `print` in application code.
- No new heavyweight runtime dependencies (no PyTorch/Paddle). Ask first if you need one.
