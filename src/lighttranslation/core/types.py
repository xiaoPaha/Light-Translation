"""Plain data structures shared across OCR, translation, UI and tests."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    @property
    def right(self) -> int:
        return self.x + self.w

    @property
    def bottom(self) -> int:
        return self.y + self.h

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2

    @property
    def area(self) -> int:
        return max(0, self.w) * max(0, self.h)

    def union(self, other: "Rect") -> "Rect":
        x0 = min(self.x, other.x)
        y0 = min(self.y, other.y)
        x1 = max(self.right, other.right)
        y1 = max(self.bottom, other.bottom)
        return Rect(x0, y0, x1 - x0, y1 - y0)

    def vertical_overlap(self, other: "Rect") -> float:
        top = max(self.y, other.y)
        bottom = min(self.bottom, other.bottom)
        overlap = max(0, bottom - top)
        smallest = max(1, min(self.h, other.h))
        return overlap / smallest

    def to_tuple(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.w, self.h)

    @classmethod
    def from_points(cls, points: list[tuple[float, float]] | tuple[tuple[float, float], ...]) -> "Rect":
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        x0, y0 = min(xs), min(ys)
        return cls(int(round(x0)), int(round(y0)), int(round(max(xs) - x0)), int(round(max(ys) - y0)))


@dataclass
class OcrLine:
    text: str
    confidence: float
    box: Rect
    points: tuple[tuple[float, float], ...] = ()

    @property
    def normalized_text(self) -> str:
        return " ".join(self.text.split())


@dataclass
class OcrResult:
    lines: list[OcrLine] = field(default_factory=list)
    width: int = 0
    height: int = 0
    elapsed_ms: float = 0.0
    lang: str = ""

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)


@dataclass
class TranslatedLine:
    source: str
    translation: str
    confidence: float
    box: Rect
    note: str = ""


@dataclass
class PipelineResult:
    lines: list[TranslatedLine] = field(default_factory=list)
    source_lang: str = "en"
    target_lang: str = "zh"
    image_width: int = 0
    image_height: int = 0
    ocr_ms: float = 0.0
    translate_ms: float = 0.0
    total_ms: float = 0.0
    engine_label: str = ""

    @property
    def source_text(self) -> str:
        return "\n".join(line.source for line in self.lines)

    @property
    def translated_text(self) -> str:
        return "\n".join(line.translation for line in self.lines)
