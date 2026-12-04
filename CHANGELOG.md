# Changelog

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
