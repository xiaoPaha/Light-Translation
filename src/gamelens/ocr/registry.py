"""Locate OCR model files on disk (bundled or downloaded)."""

from __future__ import annotations

from pathlib import Path

from .. import paths
from ..core.catalog import OCR_PACK_BY_ID, ModelPack, bundled_ocr_dir, ocr_pack_for_language
from .recognizers import RecModelSpec


class MissingOcrModel(RuntimeError):
    def __init__(self, pack_id: str | None) -> None:
        self.pack_id = pack_id
        super().__init__(
            f"缺少 OCR 识别模型：{pack_id or '未知'}。请在“模型”页面下载后重试。"
        )


def detector_path() -> Path:
    candidates = (
        paths.ocr_models_dir() / "det" / "ppocr_v3_det.onnx",
        paths.bundled_models_dir() / "ocr" / "det" / "ppocr_v3_det.onnx",
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("检测模型 det/ppocr_v3_det.onnx 不存在")


def _pack_search_dirs(pack_id: str) -> tuple[Path, Path]:
    return (
        paths.ocr_models_dir() / "rec" / pack_id,
        bundled_ocr_dir(pack_id),
    )


def resolve_ocr_spec(pack_id: str) -> RecModelSpec | None:
    pack: ModelPack | None = OCR_PACK_BY_ID.get(pack_id)
    if pack is None:
        return None
    for folder in _pack_search_dirs(pack_id):
        model = folder / "model.onnx"
        if not model.exists():
            continue
        if pack_id == "myanmar":
            return RecModelSpec(
                pack_id=pack_id,
                model_path=model,
                dict_path=None,
                kind="myanmar",
                img_height=32,
            )
        dict_path = folder / "dict.txt"
        return RecModelSpec(
            pack_id=pack_id,
            model_path=model,
            dict_path=dict_path if dict_path.exists() else None,
            kind="ppocr",
            img_height=48,
        )
    return None


def spec_for_language(lang_code: str) -> RecModelSpec | None:
    pack_id = ocr_pack_for_language(lang_code)
    if not pack_id:
        return None
    return resolve_ocr_spec(pack_id)


def available_languages() -> list[str]:
    from ..languages import source_languages

    result = []
    for lang in source_languages():
        if lang.ocr_model and resolve_ocr_spec(lang.ocr_model):
            result.append(lang.code)
    return result


def missing_pack_for_language(lang_code: str) -> str | None:
    pack_id = ocr_pack_for_language(lang_code)
    if pack_id and resolve_ocr_spec(pack_id) is None:
        return pack_id
    return None
