"""Language registry shared by OCR, translation and the UI.

The data here is intentionally plain Python (no Qt imports) so it can be used by
tests, CLI tools and the model downloader.
"""

from __future__ import annotations

from dataclasses import dataclass

# Script families. Used by the OCR line builder (whether to insert spaces) and by
# the experimental automatic language detector.
SCRIPT_LATIN = "latin"
SCRIPT_CYRILLIC = "cyrillic"
SCRIPT_THAI = "thai"
SCRIPT_MYANMAR = "myanmar"
SCRIPT_CJK = "cjk"
SCRIPT_HANGUL = "hangul"
SCRIPT_ARABIC = "arabic"
SCRIPT_DEVANAGARI = "devanagari"
SCRIPT_GREEK = "greek"
SCRIPT_HEBREW = "hebrew"
SCRIPT_TAMIL = "tamil"
SCRIPT_TELUGU = "telugu"

SPACED_SCRIPTS = {SCRIPT_LATIN, SCRIPT_CYRILLIC, SCRIPT_GREEK, SCRIPT_HEBREW, SCRIPT_DEVANAGARI, SCRIPT_ARABIC}


@dataclass(frozen=True)
class Language:
    code: str
    name_zh: str
    name_en: str
    nllb: str
    script: str
    ocr_model: str | None = None
    # Whether this language is a sensible OCR *source* choice in the UI.
    ocr_source: bool = False
    # Whether this language is offered as a translation target.
    target: bool = True
    # Native label, shown as a hint in combo boxes.
    native: str = ""

    @property
    def spaced(self) -> bool:
        return self.script in SPACED_SCRIPTS


# fmt: off
LANGUAGES: tuple[Language, ...] = (
    Language("en", "英语", "English", "eng_Latn", SCRIPT_LATIN, "english", True, True, "English"),
    Language("zh", "中文", "Chinese", "zho_Hans", SCRIPT_CJK, "chinese", True, True, "中文"),
    Language("ja", "日语", "Japanese", "jpn_Jpan", SCRIPT_CJK, "chinese", True, True, "日本語"),
    Language("ko", "韩语", "Korean", "kor_Hang", SCRIPT_HANGUL, "korean", True, True, "한국어"),
    Language("th", "泰语", "Thai", "tha_Thai", SCRIPT_THAI, "thai", True, True, "ไทย"),
    Language("ru", "俄语", "Russian", "rus_Cyrl", SCRIPT_CYRILLIC, "eslav", True, True, "Русский"),
    Language("my", "缅甸语", "Burmese", "mya_Mymr", SCRIPT_MYANMAR, "myanmar", True, True, "မြန်မာ"),
    Language("uk", "乌克兰语", "Ukrainian", "ukr_Cyrl", SCRIPT_CYRILLIC, "eslav", True, True, "Українська"),
    Language("bg", "保加利亚语", "Bulgarian", "bul_Cyrl", SCRIPT_CYRILLIC, "eslav", True, True, "Български"),
    Language("fr", "法语", "French", "fra_Latn", SCRIPT_LATIN, "latin", True, True, "Français"),
    Language("de", "德语", "German", "deu_Latn", SCRIPT_LATIN, "latin", True, True, "Deutsch"),
    Language("es", "西班牙语", "Spanish", "spa_Latn", SCRIPT_LATIN, "latin", True, True, "Español"),
    Language("it", "意大利语", "Italian", "ita_Latn", SCRIPT_LATIN, "latin", True, True, "Italiano"),
    Language("pt", "葡萄牙语", "Portuguese", "por_Latn", SCRIPT_LATIN, "latin", True, True, "Português"),
    Language("nl", "荷兰语", "Dutch", "nld_Latn", SCRIPT_LATIN, "latin", True, True, "Nederlands"),
    Language("pl", "波兰语", "Polish", "pol_Latn", SCRIPT_LATIN, "latin", True, True, "Polski"),
    Language("cs", "捷克语", "Czech", "ces_Latn", SCRIPT_LATIN, "latin", True, True, "Čeština"),
    Language("sv", "瑞典语", "Swedish", "swe_Latn", SCRIPT_LATIN, "latin", True, True, "Svenska"),
    Language("da", "丹麦语", "Danish", "dan_Latn", SCRIPT_LATIN, "latin", True, True, "Dansk"),
    Language("no", "挪威语", "Norwegian", "nob_Latn", SCRIPT_LATIN, "latin", True, True, "Norsk"),
    Language("fi", "芬兰语", "Finnish", "fin_Latn", SCRIPT_LATIN, "latin", True, True, "Suomi"),
    Language("tr", "土耳其语", "Turkish", "tur_Latn", SCRIPT_LATIN, "latin", True, True, "Türkçe"),
    Language("vi", "越南语", "Vietnamese", "vie_Latn", SCRIPT_LATIN, "latin", True, True, "Tiếng Việt"),
    Language("id", "印尼语", "Indonesian", "ind_Latn", SCRIPT_LATIN, "latin", True, True, "Bahasa Indonesia"),
    Language("ms", "马来语", "Malay", "msa_Latn", SCRIPT_LATIN, "latin", True, True, "Bahasa Melayu"),
    Language("tl", "菲律宾语", "Filipino", "tgl_Latn", SCRIPT_LATIN, "latin", True, True, "Filipino"),
    Language("ro", "罗马尼亚语", "Romanian", "ron_Latn", SCRIPT_LATIN, "latin", True, True, "Română"),
    Language("hu", "匈牙利语", "Hungarian", "hun_Latn", SCRIPT_LATIN, "latin", True, True, "Magyar"),
    Language("ar", "阿拉伯语", "Arabic", "arb_Arab", SCRIPT_ARABIC, "arabic", True, True, "العربية"),
    Language("fa", "波斯语", "Persian", "pes_Arab", SCRIPT_ARABIC, "arabic", True, True, "فارسی"),
    Language("ur", "乌尔都语", "Urdu", "urd_Arab", SCRIPT_ARABIC, "arabic", True, True, "اردو"),
    Language("hi", "印地语", "Hindi", "hin_Deva", SCRIPT_DEVANAGARI, "hindi", True, True, "हिन्दी"),
    Language("el", "希腊语", "Greek", "ell_Grek", SCRIPT_GREEK, "greek", True, True, "Ελληνικά"),
    Language("he", "希伯来语", "Hebrew", "heb_Hebr", SCRIPT_HEBREW, None, False, True, "עברית"),
    Language("km", "高棉语", "Khmer", "khm_Khmr", SCRIPT_THAI, None, False, True, "ខ្មែរ"),
    Language("lo", "老挝语", "Lao", "lao_Laoo", SCRIPT_THAI, None, False, True, "ລາວ"),
    Language("si", "僧伽罗语", "Sinhala", "sin_Sinh", SCRIPT_THAI, None, False, True, "සිංහල"),
    Language("bn", "孟加拉语", "Bengali", "ben_Beng", SCRIPT_DEVANAGARI, None, False, True, "বাংলা"),
    Language("ta", "泰米尔语", "Tamil", "tam_Taml", SCRIPT_TAMIL, "tamil", True, True, "தமிழ்"),
    Language("te", "泰卢固语", "Telugu", "tel_Telu", SCRIPT_TELUGU, "telugu", True, True, "తెలుగు"),
    Language("sw", "斯瓦希里语", "Swahili", "swh_Latn", SCRIPT_LATIN, "latin", True, True, "Kiswahili"),
    Language("af", "南非荷兰语", "Afrikaans", "afr_Latn", SCRIPT_LATIN, "latin", True, True, "Afrikaans"),
    Language("uz", "乌兹别克语", "Uzbek", "uzb_Latn", SCRIPT_LATIN, "latin", True, True, "Oʻzbekcha"),
    Language("is", "冰岛语", "Icelandic", "isl_Latn", SCRIPT_LATIN, "latin", True, True, "Íslenska"),
)
# fmt: on

LANG_BY_CODE: dict[str, Language] = {lang.code: lang for lang in LANGUAGES}

_SOURCE = tuple(lang for lang in LANGUAGES if lang.ocr_source)
_TARGET = tuple(lang for lang in LANGUAGES if lang.target)

# Languages whose scripts have no spaces between words.
_NO_SPACE_SCRIPTS = {SCRIPT_CJK, SCRIPT_THAI, SCRIPT_MYANMAR, SCRIPT_HANGUL}


def normalize_code(code: str | None, default: str = "en") -> str:
    if not code:
        return default
    base = code.replace("_", "-").split("-")[0].lower()
    return base if base in LANG_BY_CODE else default


def get_language(code: str) -> Language:
    return LANG_BY_CODE.get(normalize_code(code), LANG_BY_CODE["en"])


def source_languages() -> tuple[Language, ...]:
    return _SOURCE


def target_languages() -> tuple[Language, ...]:
    return _TARGET


def name_of(code: str, ui_lang: str = "zh") -> str:
    lang = get_language(code)
    return lang.name_zh if ui_lang == "zh" else lang.name_en


def label_of(code: str, ui_lang: str = "zh") -> str:
    lang = get_language(code)
    primary = lang.name_zh if ui_lang == "zh" else lang.name_en
    secondary = lang.name_en if ui_lang == "zh" else lang.name_zh
    shown = secondary
    native = ""
    if lang.native and lang.native not in (primary, secondary):
        native = f" · {lang.native}"
    return f"{primary} ({shown}){native}"


def uses_spaces(code: str) -> bool:
    return get_language(code).script in SPACED_SCRIPTS


def ocr_model_for(code: str) -> str | None:
    return get_language(code).ocr_model


# Unicode ranges per script, used by the lightweight script scorer.
SCRIPT_RANGES: dict[str, tuple[tuple[int, int], ...]] = {
    SCRIPT_LATIN: ((0x0041, 0x024F), (0x1E00, 0x1EFF)),
    SCRIPT_CYRILLIC: ((0x0400, 0x04FF), (0x0500, 0x052F)),
    SCRIPT_GREEK: ((0x0370, 0x03FF), (0x1F00, 0x1FFF)),
    SCRIPT_HEBREW: ((0x0590, 0x05FF),),
    SCRIPT_ARABIC: ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)),
    SCRIPT_DEVANAGARI: ((0x0900, 0x097F),),
    SCRIPT_THAI: ((0x0E00, 0x0E7F),),
    SCRIPT_MYANMAR: ((0x1000, 0x109F), (0xA9E0, 0xA9FF), (0xAA60, 0xAA7F)),
    SCRIPT_TAMIL: ((0x0B80, 0x0BFF),),
    SCRIPT_TELUGU: ((0x0C00, 0x0C7F),),
    SCRIPT_HANGUL: ((0xAC00, 0xD7AF), (0x1100, 0x11FF), (0x3130, 0x318F)),
    SCRIPT_CJK: ((0x4E00, 0x9FFF), (0x3400, 0x4DBF), (0x3040, 0x30FF), (0xFF66, 0xFF9F)),
}


def script_of_char(ch: str) -> str | None:
    cp = ord(ch)
    for script, ranges in SCRIPT_RANGES.items():
        for lo, hi in ranges:
            if lo <= cp <= hi:
                return script
    return None


def script_ratio(text: str, script: str) -> float:
    """Fraction of letters that belong to ``script`` (1.0 for empty text)."""
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return 0.0
    wanted = 0
    for ch in letters:
        if script_of_char(ch) == script:
            wanted += 1
    return wanted / len(letters)


def is_valid_source(code: str) -> bool:
    lang = get_language(code)
    return bool(lang.ocr_source)


def display_lang_short(code: str) -> str:
    return get_language(code).name_zh
