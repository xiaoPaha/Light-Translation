"""Background workers: capture+translate, live mode, model downloads."""

from __future__ import annotations

import logging
import threading
import time

import cv2
import numpy as np
from PySide6.QtCore import QPoint, QRect, QThread, Signal

from ..core.capture import ScreenCapture
from ..core.models import Progress, download_pack
from ..core.pipeline import TranslationPipeline
from ..core.types import PipelineResult
from ..core.catalog import ModelPack

log = logging.getLogger(__name__)


class TranslateWorker(QThread):
    result_ready = Signal(object, object)  # PipelineResult, frame (ndarray)
    failed = Signal(str)

    def __init__(
        self,
        pipeline: TranslationPipeline,
        frame: np.ndarray,
        source: str,
        target: str,
        *,
        use_cache: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.pipeline = pipeline
        self.frame = frame
        self.source = source
        self.target = target
        self.use_cache = use_cache

    def run(self) -> None:  # noqa: D401
        try:
            result = self.pipeline.run(self.frame, self.source, self.target, use_cache=self.use_cache)
        except Exception as exc:  # noqa: BLE001 - surfaced to the UI
            log.exception("Translation failed")
            self.failed.emit(str(exc))
            return
        self.result_ready.emit(result, self.frame)


class LiveWorker(QThread):
    result_ready = Signal(object, object)  # PipelineResult, frame
    failed = Signal(str)
    tick = Signal(str)

    def __init__(
        self,
        pipeline: TranslationPipeline,
        region: QRect,
        source: str,
        target: str,
        *,
        interval_ms: int = 900,
        diff_threshold: float = 2.5,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.pipeline = pipeline
        self.region = QRect(region)
        self.source = source
        self.target = target
        self.interval_ms = max(300, int(interval_ms))
        self.diff_threshold = float(diff_threshold)
        self._stop = threading.Event()
        self._capture = ScreenCapture()
        self._last_small: np.ndarray | None = None
        self._last_text = ""

    def stop(self) -> None:
        self._stop.set()

    def run(self) -> None:  # noqa: D401
        try:
            while not self._stop.is_set():
                started = time.monotonic()
                try:
                    frame = self._capture.grab(
                        self.region.x(), self.region.y(), self.region.width(), self.region.height()
                    )
                except Exception as exc:  # noqa: BLE001
                    self.failed.emit(f"截图失败：{exc}")
                    break
                small = _thumbnail(frame)
                if self._should_process(small):
                    try:
                        result = self.pipeline.run(
                            frame, self.source, self.target, use_cache=True
                        )
                    except Exception as exc:  # noqa: BLE001
                        self.failed.emit(str(exc))
                        break
                    text_signature = "\n".join(line.source for line in result.lines)
                    self._last_small = small
                    if result.lines and text_signature != self._last_text:
                        self._last_text = text_signature
                        self.result_ready.emit(result, frame)
                    self.tick.emit(f"{len(result.lines)} 行 · {result.total_ms:.0f} ms")
                elapsed = time.monotonic() - started
                wait = max(0.05, self.interval_ms / 1000.0 - elapsed)
                self._stop.wait(wait)
        finally:
            self._capture.close()

    def _should_process(self, small: np.ndarray) -> bool:
        if self._last_small is None:
            return True
        if self._last_small.shape != small.shape:
            return True
        diff = float(np.mean(np.abs(small.astype(np.int16) - self._last_small.astype(np.int16))))
        return diff >= self.diff_threshold


def _thumbnail(frame: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
    return cv2.resize(gray, (96, 54), interpolation=cv2.INTER_AREA)


class DownloadWorker(QThread):
    progress = Signal(object)
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, pack: ModelPack, parent=None) -> None:
        super().__init__(parent)
        self.pack = pack
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    def run(self) -> None:  # noqa: D401
        try:
            download_pack(
                self.pack,
                progress=lambda p: self.progress.emit(p),
                cancel=self._cancel,
            )
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))
            return
        self.completed.emit(self.pack.id)
