"""Catalogue of bundled and downloadable models.

Only metadata lives here: no network access and no Qt. The installer in
``gamelens.core.models`` consumes these definitions.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .. import paths


@dataclass(frozen=True)
class ModelFile:
    path: str  # destination, relative to the pack directory
    repo: str  # Hugging Face repository id
    remote: str  # path inside the repository
    size: int = 0
    sha256: str = ""


@dataclass(frozen=True)
class ModelPack:
    id: str
    kind: str  # "ocr" | "translation"
    name_zh: str
    name_en: str
    description_zh: str
    description_en: str
    size_mb: float
    languages: tuple[str, ...] = ()
    files: tuple[ModelFile, ...] = ()
    bundled: bool = False
    license: str = ""
    license_url: str = ""
    homepage: str = ""
    recommended: bool = False

    @property
    def title(self) -> str:
        return self.name_zh


# --------------------------------------------------------------------------- OCR
_OCR_REPO = "monkt/paddleocr-onnx"

OCR_BUNDLED: tuple[ModelPack, ...] = (
    ModelPack(
        id="english",
        kind="ocr",
        name_zh="英语",
        name_en="English",
        description_zh="PP-OCRv5 英文识别模型，内置，开箱即用。",
        description_en="PP-OCRv5 English recognizer (bundled).",
        size_mb=7.8,
        languages=("en",),
        bundled=True,
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
        recommended=True,
    ),
    ModelPack(
        id="thai",
        kind="ocr",
        name_zh="泰语",
        name_en="Thai",
        description_zh="PP-OCRv5 泰语识别模型，同时支持英文混排。",
        description_en="PP-OCRv5 Thai recognizer, also handles Latin text.",
        size_mb=7.9,
        languages=("th",),
        bundled=True,
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
        recommended=True,
    ),
    ModelPack(
        id="eslav",
        kind="ocr",
        name_zh="俄语 / 东斯拉夫语",
        name_en="Russian / East Slavic",
        description_zh="PP-OCRv5 东斯拉夫语识别模型，支持俄语、乌克兰语、白俄罗斯语、保加利亚语。",
        description_en="PP-OCRv5 East Slavic recognizer: Russian, Ukrainian, Belarusian, Bulgarian.",
        size_mb=7.9,
        languages=("ru", "uk", "bg"),
        bundled=True,
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
        recommended=True,
    ),
    ModelPack(
        id="myanmar",
        kind="ocr",
        name_zh="缅甸语",
        name_en="Burmese",
        description_zh="轻量 CRNN 缅甸语识别模型（8.9 MB），会自动把游戏截图转换成扫描件风格。",
        description_en="Compact CRNN Burmese recognizer (8.9 MB) with scan-style preprocessing.",
        size_mb=8.9,
        languages=("my",),
        bundled=True,
        license="Apache-2.0",
        homepage="https://huggingface.co/ksithu/myanmar-crnn-ocr",
        recommended=True,
    ),
)

OCR_OPTIONAL: tuple[ModelPack, ...] = (
    ModelPack(
        id="latin",
        kind="ocr",
        name_zh="西欧 / 拉丁语系",
        name_en="Western European (Latin)",
        description_zh="覆盖法语、德语、西班牙语、意大利语、葡萄牙语、荷兰语、波兰语、土耳其语、越南语等 30 多种语言。",
        description_en="French, German, Spanish, Italian, Portuguese, Dutch, Polish, Turkish, Vietnamese and 20+ more.",
        size_mb=7.5,
        languages=("fr", "de", "es", "it", "pt", "nl", "pl", "cs", "sv", "da", "no", "fi", "tr", "vi", "id", "ms", "tl", "ro", "hu", "sw", "af", "uz", "is"),
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
    ),
    ModelPack(
        id="korean",
        kind="ocr",
        name_zh="韩语",
        name_en="Korean",
        description_zh="PP-OCRv5 韩语识别模型。",
        description_en="PP-OCRv5 Korean recognizer.",
        size_mb=13.0,
        languages=("ko",),
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
    ),
    ModelPack(
        id="chinese",
        kind="ocr",
        name_zh="中文 / 日语",
        name_en="Chinese / Japanese",
        description_zh="PP-OCRv5 中文识别模型（含日文假名），体积较大（约 81 MB）。",
        description_en="PP-OCRv5 Chinese recognizer (includes Japanese kana), ~81 MB.",
        size_mb=81.0,
        languages=("zh", "ja"),
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
    ),
    ModelPack(
        id="greek",
        kind="ocr",
        name_zh="希腊语",
        name_en="Greek",
        description_zh="PP-OCRv5 希腊语识别模型。",
        description_en="PP-OCRv5 Greek recognizer.",
        size_mb=7.4,
        languages=("el",),
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
    ),
    ModelPack(
        id="arabic",
        kind="ocr",
        name_zh="阿拉伯语 / 波斯语 / 乌尔都语",
        name_en="Arabic / Persian / Urdu",
        description_zh="阿拉伯字母识别模型（PP-OCRv3）。",
        description_en="Arabic-script recognizer (PP-OCRv3).",
        size_mb=8.6,
        languages=("ar", "fa", "ur"),
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
    ),
    ModelPack(
        id="hindi",
        kind="ocr",
        name_zh="印地语 / 天城文",
        name_en="Hindi / Devanagari",
        description_zh="天城文识别模型（PP-OCRv3）。",
        description_en="Devanagari recognizer (PP-OCRv3).",
        size_mb=8.6,
        languages=("hi",),
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
    ),
    ModelPack(
        id="tamil",
        kind="ocr",
        name_zh="泰米尔语",
        name_en="Tamil",
        description_zh="泰米尔语识别模型（PP-OCRv3）。",
        description_en="Tamil recognizer (PP-OCRv3).",
        size_mb=8.6,
        languages=("ta",),
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
    ),
    ModelPack(
        id="telugu",
        kind="ocr",
        name_zh="泰卢固语",
        name_en="Telugu",
        description_zh="泰卢固语识别模型（PP-OCRv3）。",
        description_en="Telugu recognizer (PP-OCRv3).",
        size_mb=8.6,
        languages=("te",),
        license="Apache-2.0",
        homepage="https://huggingface.co/monkt/paddleocr-onnx",
    ),
)

_OCR_REMOTE = {
    "latin": ("languages/latin/rec.onnx", "languages/latin/dict.txt"),
    "korean": ("languages/korean/rec.onnx", "languages/korean/dict.txt"),
    "chinese": ("languages/chinese/rec.onnx", "languages/chinese/dict.txt"),
    "greek": ("languages/greek/rec.onnx", "languages/greek/dict.txt"),
    "arabic": ("languages/arabic/rec.onnx", "languages/arabic/dict.txt"),
    "hindi": ("languages/hindi/rec.onnx", "languages/hindi/dict.txt"),
    "tamil": ("languages/tamil/rec.onnx", "languages/tamil/dict.txt"),
    "telugu": ("languages/telugu/rec.onnx", "languages/telugu/dict.txt"),
}

# Attach file lists (dataclasses are frozen, so rebuild them with files).
OCR_OPTIONAL = tuple(
    ModelPack(
        **{
            **pack.__dict__,
            "files": (
                ModelFile("model.onnx", _OCR_REPO, _OCR_REMOTE[pack.id][0]),
                ModelFile("dict.txt", _OCR_REPO, _OCR_REMOTE[pack.id][1]),
            ),
        }
    )
    for pack in OCR_OPTIONAL
)

OCR_PACKS: tuple[ModelPack, ...] = OCR_BUNDLED + OCR_OPTIONAL

# --------------------------------------------------------------------- Translation
NLLB_REPO = "Serkan007/CTranslate2-nllb-200-int8"
_OPUS_EN_ZH = "gaudi/opus-mt-en-zh-ctranslate2"
_OPUS_ZH_EN = "gaudi/opus-mt-zh-en-ctranslate2"

TRANSLATION_PACKS: tuple[ModelPack, ...] = (
    ModelPack(
        id="nllb-600m-int8",
        kind="translation",
        name_zh="NLLB-200 完整多语包（推荐）",
        name_en="NLLB-200 distilled 600M (full)",
        description_zh="覆盖 200 种语言，含泰语、俄语、缅甸语，可直译为中文。INT8 量化，CPU 可跑。",
        description_en="200 languages including Thai, Russian and Burmese, direct translation to Chinese. INT8 quantised, CPU friendly.",
        size_mb=651.0,
        files=(
            ModelFile("config.json", NLLB_REPO, "config.json", 223, "8f6496adfc930cbfecbe8281112197705c488fab47d34b4829b06d7f478909af"),
            ModelFile("generation_config.json", NLLB_REPO, "generation_config.json", 189, "0bb604cdb8392649176935a447ce994128f170a6908c135a17d0e3dfb8113cb2"),
            ModelFile("model.bin", NLLB_REPO, "model.bin", 622596105, "8121bae4e639c16e3f61bd0eadf26e4f53a6e731f8b7bffbbc674a5757f772a2"),
            ModelFile("sentencepiece.bpe.model", NLLB_REPO, "sentencepiece.bpe.model", 4852054, "14bb8dfb35c0ffdea7bc01e56cea38b9e3d5efcdcb9c251d6b40538e1aab555a"),
            ModelFile("shared_vocabulary.json", NLLB_REPO, "shared_vocabulary.json", 5921176, "af53bfd0e6f726209e7325e45b87ab3b14e5856f7d42d7b9be91de3287c45267"),
            ModelFile("special_tokens_map.json", NLLB_REPO, "special_tokens_map.json", 3548, "992bd4ed610d644d6823081937bcc91bb8878dd556cea4ae5327f2480361330e"),
            ModelFile("tokenizer.json", NLLB_REPO, "tokenizer.json", 17331176, "e316b82de11d0f951f370943b3c438311629547285129b0b81dadabd01bca665"),
            ModelFile("tokenizer_config.json", NLLB_REPO, "tokenizer_config.json", 564, "d1aa8c3697d3e35674f97b5b7e9c99d22b010f528e80140257d97316be90d044"),
        ),
        license="CC-BY-NC-4.0",
        license_url="https://huggingface.co/facebook/nllb-200-distilled-600M",
        homepage="https://huggingface.co/Serkan007/CTranslate2-nllb-200-int8",
        recommended=True,
    ),
    ModelPack(
        id="opus-en-zh",
        kind="translation",
        name_zh="实验性 · 轻量英语 → 中文",
        name_en="Experimental: Lite English → Chinese (OPUS-MT)",
        description_zh="仅 160 MB，英语翻译为中文。只玩英文游戏时下载它即可。",
        description_en="Only 160 MB, translates English to Chinese. Ideal for English-only games.",
        size_mb=160.0,
        languages=("en", "zh"),
        files=(
            ModelFile("config.json", _OPUS_EN_ZH, "config.json"),
            ModelFile("model.bin", _OPUS_EN_ZH, "model.bin"),
            ModelFile("shared_vocabulary.json", _OPUS_EN_ZH, "shared_vocabulary.json"),
            ModelFile("source.spm", _OPUS_EN_ZH, "source.spm"),
            ModelFile("target.spm", _OPUS_EN_ZH, "target.spm"),
            ModelFile("tokenizer_config.json", _OPUS_EN_ZH, "tokenizer_config.json"),
        ),
        license="CC-BY-4.0",
        license_url="https://huggingface.co/Helsinki-NLP/opus-mt-en-zh",
        homepage="https://huggingface.co/gaudi/opus-mt-en-zh-ctranslate2",
    ),
    ModelPack(
        id="opus-zh-en",
        kind="translation",
        name_zh="实验性 · 轻量中文 → 英语",
        name_en="Experimental: Lite Chinese → English (OPUS-MT)",
        description_zh="仅 160 MB，把中文翻译成英语，适合和 opus-en-zh 配套使用。",
        description_en="Only 160 MB, translates Chinese to English.",
        size_mb=160.0,
        languages=("zh", "en"),
        files=(
            ModelFile("config.json", _OPUS_ZH_EN, "config.json"),
            ModelFile("model.bin", _OPUS_ZH_EN, "model.bin"),
            ModelFile("shared_vocabulary.json", _OPUS_ZH_EN, "shared_vocabulary.json"),
            ModelFile("source.spm", _OPUS_ZH_EN, "source.spm"),
            ModelFile("target.spm", _OPUS_ZH_EN, "target.spm"),
            ModelFile("tokenizer_config.json", _OPUS_ZH_EN, "tokenizer_config.json"),
        ),
        license="CC-BY-4.0",
        license_url="https://huggingface.co/Helsinki-NLP/opus-mt-zh-en",
        homepage="https://huggingface.co/gaudi/opus-mt-zh-en-ctranslate2",
    ),
)

PACK_BY_ID: dict[str, ModelPack] = {p.id: p for p in (*OCR_PACKS, *TRANSLATION_PACKS)}

OCR_PACK_BY_ID = {p.id: p for p in OCR_PACKS}
TRANSLATION_PACK_BY_ID = {p.id: p for p in TRANSLATION_PACKS}


def pack_install_dir(pack: ModelPack):
    if pack.kind == "ocr":
        return paths.ocr_models_dir() / "rec" / pack.id
    return paths.translation_models_dir() / pack.id


def bundled_ocr_dir(pack_id: str):
    return paths.bundled_models_dir() / "ocr" / "rec" / pack_id


def is_pack_installed(pack: ModelPack) -> bool:
    if pack.bundled:
        folder = bundled_ocr_dir(pack.id)
        return (folder / "model.onnx").exists()
    folder = pack_install_dir(pack)
    if pack.kind == "ocr":
        return (folder / "model.onnx").exists() and (folder / "dict.txt").exists()
    return (folder / "model.bin").exists()


def installed_ocr_packs() -> list[str]:
    return [p.id for p in OCR_PACKS if is_pack_installed(p)]


def installed_translation_packs() -> list[str]:
    return [p.id for p in TRANSLATION_PACKS if is_pack_installed(p)]


def ocr_pack_for_language(lang_code: str) -> str | None:
    for pack in OCR_PACKS:
        if lang_code in pack.languages:
            return pack.id
    return None
