"""Append-only translation history stored as JSON lines."""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path

from .. import paths
from .types import PipelineResult

log = logging.getLogger(__name__)

MAX_ENTRIES = 500


@dataclass
class HistoryEntry:
    timestamp: float
    source_lang: str
    target_lang: str
    source_text: str
    translated_text: str
    engine: str

    @property
    def title(self) -> str:
        first = self.source_text.strip().splitlines()
        text = first[0] if first else ""
        return text[:60]


class HistoryStore:
    def __init__(self, path: Path | None = None, limit: int = MAX_ENTRIES) -> None:
        self.path = path or paths.history_path()
        self.limit = limit

    def append_result(self, result: PipelineResult) -> None:
        if not result.lines:
            return
        entry = HistoryEntry(
            timestamp=time.time(),
            source_lang=result.source_lang,
            target_lang=result.target_lang,
            source_text=result.source_text,
            translated_text=result.translated_text,
            engine=result.engine_label,
        )
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry.__dict__, ensure_ascii=False) + "\n")
            self._trim()
        except OSError as exc:
            log.warning("Could not write history: %s", exc)

    def _trim(self) -> None:
        try:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return
        if len(lines) <= self.limit:
            return
        keep = lines[-self.limit :]
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text("\n".join(keep) + "\n", encoding="utf-8")
        tmp.replace(self.path)

    def load(self, limit: int = 100) -> list[HistoryEntry]:
        if not self.path.exists():
            return []
        entries: list[HistoryEntry] = []
        try:
            for raw in self.path.read_text(encoding="utf-8").splitlines()[-limit:]:
                try:
                    data = json.loads(raw)
                    entries.append(
                        HistoryEntry(
                            timestamp=float(data.get("timestamp", 0)),
                            source_lang=str(data.get("source_lang", "en")),
                            target_lang=str(data.get("target_lang", "zh")),
                            source_text=str(data.get("source_text", "")),
                            translated_text=str(data.get("translated_text", "")),
                            engine=str(data.get("engine", "")),
                        )
                    )
                except (ValueError, TypeError):
                    continue
        except OSError:
            return []
        entries.reverse()
        return entries

    def clear(self) -> None:
        try:
            self.path.unlink(missing_ok=True)
        except OSError as exc:
            log.warning("Could not clear history: %s", exc)
