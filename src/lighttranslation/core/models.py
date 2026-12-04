"""Model download / install / removal utilities (Qt-free)."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .. import __version__, paths
from .catalog import ModelFile, ModelPack, pack_install_dir

log = logging.getLogger(__name__)

DOWNLOAD_ENDPOINTS = (
    "https://hf-mirror.com",
    "https://huggingface.co",
)

CHUNK_SIZE = 512 * 1024
USER_AGENT = f"LightTranslation/{__version__} (+https://github.com/your-name/light-translation)"


class DownloadError(RuntimeError):
    pass


class DownloadCancelled(DownloadError):
    pass


@dataclass
class Progress:
    pack_id: str
    filename: str
    done_bytes: int
    total_bytes: int
    file_index: int
    file_count: int
    speed_bps: float = 0.0

    @property
    def fraction(self) -> float:
        if self.total_bytes <= 0:
            return 0.0
        return min(1.0, self.done_bytes / self.total_bytes)


ProgressCallback = Callable[[Progress], None]


def pack_size_bytes(pack: ModelPack) -> int:
    total = sum(f.size for f in pack.files)
    if total:
        return total
    return int(pack.size_mb * 1024 * 1024)


def is_pack_complete(pack: ModelPack) -> bool:
    from .catalog import is_pack_installed

    return is_pack_installed(pack)


def _endpoint_url(endpoint: str, file: ModelFile) -> str:
    remote = urllib.parse.quote(file.remote, safe="/")
    return f"{endpoint.rstrip('/')}/{file.repo}/resolve/main/{remote}"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verify(path: Path, file: ModelFile) -> bool:
    if file.size and path.stat().st_size != file.size:
        return False
    if file.sha256 and _sha256(path) != file.sha256:
        return False
    return True


def _download_file(
    file: ModelFile,
    destination: Path,
    *,
    endpoints: tuple[str, ...],
    on_chunk: Callable[[int], None],
    cancel: threading.Event,
    timeout: float = 40.0,
) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    part = destination.with_name(destination.name + ".part")
    if destination.exists() and _verify(destination, file):
        on_chunk(destination.stat().st_size)
        return

    last_error: Exception | None = None
    for endpoint in endpoints:
        url = _endpoint_url(endpoint, file)
        try:
            _download_attempt(url, part, destination, file, on_chunk, cancel, timeout)
            return
        except DownloadCancelled:
            raise
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
            last_error = exc
            log.warning("Download failed from %s: %s", endpoint, exc)
            continue
    raise DownloadError(f"下载失败：{file.remote}") from last_error


def _download_attempt(
    url: str,
    part: Path,
    destination: Path,
    file: ModelFile,
    on_chunk: Callable[[int], None],
    cancel: threading.Event,
    timeout: float,
) -> None:
    existing = part.stat().st_size if part.exists() else 0
    if file.size and existing > file.size:
        part.unlink(missing_ok=True)
        existing = 0
    headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if existing:
        headers["Range"] = f"bytes={existing}-"
        log.info("Resuming %s at %d bytes", destination.name, existing)
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if existing and getattr(response, "status", 200) == 200:
            # Server ignored the Range header: start over.
            existing = 0
            part.unlink(missing_ok=True)
        mode = "ab" if existing else "wb"
        done = existing
        with part.open(mode) as fh:
            while True:
                if cancel.is_set():
                    raise DownloadCancelled("下载已取消")
                chunk = response.read(CHUNK_SIZE)
                if not chunk:
                    break
                fh.write(chunk)
                done += len(chunk)
                on_chunk(done)
    if file.size and part.stat().st_size != file.size:
        raise DownloadError(f"文件大小不正确：{destination.name}")
    if file.sha256:
        if _sha256(part) != file.sha256:
            part.unlink(missing_ok=True)
            raise DownloadError(f"校验失败：{destination.name}")
    os.replace(part, destination)


def download_pack(
    pack: ModelPack,
    *,
    progress: ProgressCallback | None = None,
    cancel: threading.Event | None = None,
    endpoints: tuple[str, ...] = DOWNLOAD_ENDPOINTS,
) -> Path:
    """Download every file of ``pack`` into its install directory.

    Returns the install directory. Raises ``DownloadError`` on failure and
    ``DownloadCancelled`` when ``cancel`` is set.
    """
    cancel = cancel or threading.Event()
    destination = pack_install_dir(pack)
    destination.mkdir(parents=True, exist_ok=True)
    total_files = len(pack.files)
    total_bytes = pack_size_bytes(pack)
    completed_before = 0
    pack_start = time.time()
    for index, file in enumerate(pack.files, start=1):
        if cancel.is_set():
            raise DownloadCancelled("下载已取消")
        target = destination / file.path
        if target.exists() and _verify(target, file):
            completed_before += target.stat().st_size
            if progress:
                progress(
                    Progress(
                        pack.id,
                        file.path,
                        completed_before,
                        total_bytes,
                        index,
                        total_files,
                    )
                )
            continue
        file_base = completed_before

        def on_chunk(done: int, _file_base: int = file_base, _name: str = file.path, _idx: int = index) -> None:
            if progress:
                elapsed = max(1e-6, time.time() - pack_start)
                progress(
                    Progress(
                        pack.id,
                        _name,
                        _file_base + done,
                        total_bytes,
                        _idx,
                        total_files,
                        speed_bps=(completed_before + done) / elapsed,
                    )
                )

        _download_file(
            file,
            target,
            endpoints=endpoints,
            on_chunk=on_chunk,
            cancel=cancel,
        )
        completed_before += file.size or target.stat().st_size
    _write_installed_marker(pack, destination)
    if progress:
        progress(
            Progress(pack.id, "", total_bytes, total_bytes, total_files, total_files)
        )
    return destination


def _write_installed_marker(pack: ModelPack, destination: Path) -> None:
    marker = destination / "installed.json"
    try:
        marker.write_text(
            json.dumps(
                {
                    "pack": pack.id,
                    "version": __version__,
                    "installed_at": int(time.time()),
                    "files": [f.path for f in pack.files],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    except OSError as exc:  # pragma: no cover - disk full / permissions
        log.warning("Could not write install marker: %s", exc)


def remove_pack(pack: ModelPack) -> None:
    if pack.bundled:
        raise ValueError("内置模型不能删除")
    folder = pack_install_dir(pack)
    if folder.exists():
        shutil.rmtree(folder, ignore_errors=True)


def remove_all_downloaded() -> None:
    for folder in (paths.ocr_models_dir() / "rec", paths.translation_models_dir()):
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)


def disk_usage() -> tuple[int, int]:
    """Return (downloaded model bytes, total data dir bytes)."""
    downloaded = 0
    for root in (paths.ocr_models_dir(), paths.translation_models_dir()):
        if root.exists():
            for path in root.rglob("*"):
                if path.is_file():
                    downloaded += path.stat().st_size
    total = 0
    if paths.app_data_dir().exists():
        for path in paths.app_data_dir().rglob("*"):
            if path.is_file():
                total += path.stat().st_size
    return downloaded, total


def installed_marker(pack: ModelPack) -> dict | None:
    marker = pack_install_dir(pack) / "installed.json"
    if not marker.exists():
        return None
    try:
        return json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
