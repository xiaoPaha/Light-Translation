from __future__ import annotations

from pathlib import Path

from lighttranslation import paths
from lighttranslation.core.catalog import (
    OCR_BUNDLED,
    OCR_OPTIONAL,
    PACK_BY_ID,
    TRANSLATION_PACKS,
    is_pack_installed,
)
from lighttranslation.core.models import _endpoint_url, pack_size_bytes


def test_bundled_models_are_present():
    for pack in OCR_BUNDLED:
        folder = paths.bundled_models_dir() / "ocr" / "rec" / pack.id
        assert folder.exists(), f"missing bundled OCR pack {pack.id}"
        assert (folder / "model.onnx").exists(), pack.id
        assert is_pack_installed(pack), pack.id


def test_detector_model_is_present():
    detector = paths.bundled_models_dir() / "ocr" / "det" / "ppocr_v3_det.onnx"
    assert detector.exists()


def test_pack_ids_are_unique():
    ids = [pack.id for pack in (*OCR_BUNDLED, *OCR_OPTIONAL, *TRANSLATION_PACKS)]
    assert len(ids) == len(set(ids))


def test_translation_packs_have_files_and_size():
    for pack in TRANSLATION_PACKS:
        assert pack.files, pack.id
        assert pack_size_bytes(pack) > 50 * 1024 * 1024
        assert pack.license


def test_download_urls_use_the_mirror_first():
    pack = PACK_BY_ID["nllb-600m-int8"]
    url = _endpoint_url("https://hf-mirror.com", pack.files[0])
    assert url.startswith("https://hf-mirror.com/Serkan007/CTranslate2-nllb-200-int8/resolve/main/")


def test_optional_packs_are_downloadable_definitions():
    for pack in OCR_OPTIONAL:
        assert pack.files, pack.id
        assert all(file.repo for file in pack.files)
        assert pack.size_mb > 0
