"""Offline OCR text extraction using native OS APIs (Windows WinRT OCR / macOS Vision / Tesseract)."""

from __future__ import annotations

import asyncio
import base64
import logging
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OcrResult:
    """Result of an OCR recognition attempt."""

    ok: bool
    text: str
    error: str | None = None


# Built-in Windows 10/11 WinRT OCR bridge via PowerShell (zero extra Python dependencies)
_WINDOWS_PS_OCR_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ImagePath = $env:EPHEMERAL_OCR_IMAGE

Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and
    $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await-WinRT($WinRtTask, $ResultType) {
    $netTask = $asTaskGeneric.MakeGenericMethod($ResultType).Invoke($null, @($WinRtTask))
    try {
        $netTask.Wait(-1) | Out-Null
        return $netTask.Result
    } catch {
        if ($null -ne $netTask.Exception -and $null -ne $netTask.Exception.InnerException) {
            throw $netTask.Exception.InnerException
        }
        throw
    }
}

$fileStream = [System.IO.File]::OpenRead($ImagePath)
$winrtStream = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($fileStream)
try {
    $decoder = Await-WinRT ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($winrtStream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await-WinRT ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if ($null -eq $engine) {
        $langs = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages
        if ($langs.Count -gt 0) {
            $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($langs[0])
        }
    }
    if ($null -eq $engine) {
        throw "No Windows OCR language packs installed."
    }
    $ocrResult = Await-WinRT ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $lines = $ocrResult.Lines | ForEach-Object { $_.Text }
    [Console]::Out.Write(($lines -join "`n"))
} finally {
    $winrtStream.Dispose()
    $fileStream.Dispose()
}
"""


def _extract_windows_winrt_python(image_path: Path) -> OcrResult | None:
    """Fast path if optional `winrt-Windows.Media.Ocr` packages are installed."""
    try:
        from winrt.windows.graphics.imaging import BitmapDecoder  # type: ignore[import-not-found]
        from winrt.windows.media.ocr import OcrEngine  # type: ignore[import-not-found]
        from winrt.windows.storage import FileAccessMode, StorageFile  # type: ignore[import-not-found]
    except ImportError:
        return None

    async def _run() -> str:
        sfile = await StorageFile.get_file_from_path_async(str(image_path.resolve()))
        stream = await sfile.open_async(FileAccessMode.READ)
        try:
            decoder = await BitmapDecoder.create_async(stream)
            bitmap = await decoder.get_software_bitmap_async()
            engine = OcrEngine.try_create_from_user_profile_languages()
            if engine is None:
                langs = OcrEngine.available_recognizer_languages
                if langs:
                    engine = OcrEngine.try_create_from_language(langs[0])
            if engine is None:
                raise RuntimeError("В Windows не установлены языковые пакеты OCR.")
            result = await engine.recognize_async(bitmap)
            return "\n".join(line.text for line in result.lines)
        finally:
            stream.close()

    try:
        text = asyncio.run(_run()).strip()
        return OcrResult(ok=True, text=text)
    except Exception as exc:
        logger.debug("Python winrt OCR failed (%s), falling back to PowerShell WinRT.", exc)
        return None


def _extract_windows_powershell(image_path: Path) -> OcrResult:
    """Zero-dependency Windows 10/11 built-in WinRT OCR via silent PowerShell."""
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    encoded = base64.b64encode(_WINDOWS_PS_OCR_SCRIPT.encode("utf-16-le")).decode("ascii")
    env = os.environ.copy()
    env["EPHEMERAL_OCR_IMAGE"] = str(image_path.resolve())
    try:
        proc = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-EncodedCommand",
                encoded,
            ],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            creationflags=creation_flags,
            check=False,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout).strip()
            return OcrResult(ok=False, text="", error=err or f"OCR error (code {proc.returncode})")
        return OcrResult(ok=True, text=proc.stdout.strip())
    except Exception as exc:
        return OcrResult(ok=False, text="", error=str(exc))


def _extract_macos_vision(image_path: Path) -> OcrResult | None:
    """Offline OCR on macOS using Apple Vision framework (if pyobjc-framework-Vision is installed)."""
    try:
        import Quartz  # type: ignore[import-not-found]
        import Vision  # type: ignore[import-not-found]
        from Foundation import NSURL  # type: ignore[import-not-found]
    except ImportError:
        return None

    try:
        url = NSURL.fileURLWithPath_(str(image_path.resolve()))
        src = Quartz.CGImageSourceCreateWithURL(url, None)
        if src is None:
            return OcrResult(ok=False, text="", error="Не удалось открыть изображение.")
        cg_image = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None)

        request = Vision.VNRecognizeTextRequest.alloc().init()
        request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
        request.setUsesLanguageCorrection_(True)

        handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(cg_image, None)
        ok, err = handler.performRequests_error_([request], None)
        if not ok:
            return OcrResult(ok=False, text="", error=str(err))

        lines: list[str] = []
        for obs in request.results() or []:
            candidates = obs.topCandidates_(1)
            if candidates:
                lines.append(str(candidates[0].string()))
        return OcrResult(ok=True, text="\n".join(lines).strip())
    except Exception as exc:
        return OcrResult(ok=False, text="", error=str(exc))


def _extract_tesseract(image_path: Path) -> OcrResult:
    """Fallback offline OCR via system tesseract binary if installed."""
    tesseract_bin = shutil.which("tesseract")
    if not tesseract_bin:
        return OcrResult(
            ok=False,
            text="",
            error="OCR недоступен: установите Tesseract или pyobjc-framework-Vision (macOS).",
        )
    try:
        proc = subprocess.run(
            [tesseract_bin, str(image_path.resolve()), "stdout", "-l", "rus+eng"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=False,
        )
        if proc.returncode != 0:
            # Retry with default language if rus traineddata is missing
            proc = subprocess.run(
                [tesseract_bin, str(image_path.resolve()), "stdout"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=20,
                check=False,
            )
        if proc.returncode != 0:
            return OcrResult(ok=False, text="", error=proc.stderr.strip() or "Ошибка Tesseract OCR")
        return OcrResult(ok=True, text=proc.stdout.strip())
    except Exception as exc:
        return OcrResult(ok=False, text="", error=str(exc))


def extract_text_from_image(image_path: str | Path) -> OcrResult:
    """Extract text from a screenshot image completely offline."""
    path = Path(image_path)
    if not path.exists():
        return OcrResult(ok=False, text="", error="Файл скриншота не найден.")

    if sys.platform == "win32":
        fast = _extract_windows_winrt_python(path)
        if fast is not None:
            return fast
        return _extract_windows_powershell(path)

    if sys.platform == "darwin":
        vision_res = _extract_macos_vision(path)
        if vision_res is not None:
            return vision_res

    return _extract_tesseract(path)
