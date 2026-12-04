# Changelog

## 0.3.0 — 2026-12-05

### Added

- Renamed the product to **Light Translation / 轻译** (package
  `lighttranslation`, executable `LightTranslation.exe`, data directory
  `%LOCALAPPDATA%\LightTranslation`). Existing `GameLens` data is renamed
  automatically on first launch, so the downloaded NLLB model is kept.
- **DOTA2 对局翻译模式**: a specialised profile on top of NLLB with 100+ Dota 2
  abbreviations, hero names, item names, kill-feed/pause/disconnect handling,
  preserved `[All] Name:` prefixes, profanity kept at its original tone, and
  per-line notes for ambiguous terms (`np`, `ss`). Enable it from the translate
  page or the Models page.
- Notes are shown under each translated line in the results list.

### Changed

- Package layout moved from `src/gamelens` to `src/lighttranslation`; the
  `GAMELENS_DATA_DIR` environment variable is still accepted as a fallback.

## 0.2.0 — 2026-12-05

### Added

- Bundled the PP-OCRv5 Latin recognizer: **Vietnamese**, **Filipino**, French,
  German, Spanish, Italian, Portuguese, Dutch, Polish, Turkish and more now work
  as OCR source languages out of the box.
- Esc / click dismissal for the translation overlay. Input is observed with
  pass-through low-level hooks, so the game still receives the key or click.
- `hide_window_after_capture` setting: keep the main window out of the way after
  a screenshot translation (`Ctrl+Alt+S` brings it back).
- A "隐藏译文浮层" tray action.
- More game-term post-editing (critical strike, life steal, magic resist, ...).
- Config migration: overlay auto-hide is now 6 s (was 15 s) and the default
  hotkeys moved to `Ctrl+Alt+A/X/C/S` to avoid common game/tool conflicts.

### Removed

- The experimental OPUS-MT packs: testing showed the third-party CTranslate2
  conversion produced repeated/garbled output, so only the tested NLLB-200
  model is offered to users.

## 0.1.0 — 2026-12-04

First public release.

### Features

- Qt 6 main window with a dark theme, sidebar navigation, tray icon and global hotkeys.
- Region capture, full-screen capture and a live translation mode.
- Local OCR (ONNX Runtime):
  - PP-OCRv3 text detection,
  - PP-OCRv5 recognition for English, Thai and East Slavic (Russian/Ukrainian/Bulgarian),
  - a compact CRNN recognizer for Burmese,
  - downloadable packs for Latin, Korean, Chinese/Japanese, Greek, Arabic, Hindi, Tamil and Telugu.
- Local translation (CTranslate2):
  - NLLB-200 distilled 600M INT8 for 200 languages (CC-BY-NC-4.0),
  - optional OPUS-MT English↔Chinese lite packs.
- Click-through translation overlay with auto-hide, original-text toggle, font scaling and
  `WDA_EXCLUDEFROMCAPTURE` support.
- Model manager with mirror fallback, resume, SHA-256 verification and progress UI.
- Translation history, game-term post-editing, autostart, single-instance handling,
  HiDPI/multi-monitor mapping, portable mode.
- PyInstaller onedir packaging, GitHub Actions CI/release workflows and a headless
  `--self-test` mode.
