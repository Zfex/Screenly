"""Unit tests for core logic (config, presets, SQLite, cleanup, OCR, DND, hotkeys)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from app.config import AppConfig, TtlPreset, detect_default_screenshots_dir, format_ttl_label
from app.database import ScreenshotDatabase
from app.dnd import is_fullscreen_app_active
from app.ocr import extract_text_from_image
from app.scheduler import CleanupEngine


def test_format_ttl_label() -> None:
    assert format_ttl_label(300) == "5 мин"
    assert format_ttl_label(900) == "15 мин"
    assert format_ttl_label(3600) == "1 час"
    assert format_ttl_label(7200) == "2 часа"
    assert format_ttl_label(18000) == "5 часов"
    assert format_ttl_label(86400) == "24 часа"
    assert format_ttl_label(3 * 86400) == "3 дня"
    assert format_ttl_label(7 * 86400) == "7 дней"


def test_config_roundtrip_with_new_settings(tmp_path: Path) -> None:
    watch = tmp_path / "shots"
    watch.mkdir()

    cfg = AppConfig(
        watch_dir=str(watch),
        auto_dismiss_seconds=15,
        scheduler_interval_seconds=30,
        ttl_presets=[TtlPreset("5 мин", 300), TtlPreset("7 дней", 7 * 86400)],
        default_preset_index=0,
        popup_corner="top_left",
        theme="light",
        language="en",
        pause_on_hover=False,
        dnd_manual=True,
        dnd_fullscreen_auto=False,
        hotkeys_enabled=True,
        global_queue_hotkey="Ctrl+Shift+Q",
    )
    cfg.save(tmp_path)

    loaded = AppConfig.load(tmp_path)
    assert loaded.watch_dir == str(watch)
    assert loaded.auto_dismiss_seconds == 15
    assert loaded.ttl_presets[0] == TtlPreset("5 мин", 300)
    assert loaded.ttl_presets[1] == TtlPreset("7 дней", 7 * 86400)
    assert loaded.default_preset_index == 0
    assert loaded.default_ttl_seconds == 300
    assert loaded.popup_corner == "top_left"
    assert loaded.theme == "light"
    assert loaded.language == "en"
    assert loaded.pause_on_hover is False
    assert loaded.dnd_manual is True
    assert loaded.dnd_fullscreen_auto is False
    assert loaded.global_queue_hotkey == "Ctrl+Shift+Q"


def test_detect_default_screenshots_dir_exists(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    shots = tmp_path / "Pictures" / "Screenshots"
    shots.mkdir(parents=True)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setattr("app.config._detect_windows_screenshots_dir", lambda: None)
    monkeypatch.setattr("app.config._detect_macos_screenshots_dir", lambda: None)

    detected = detect_default_screenshots_dir()
    assert detected == shots
    assert detected.exists()


def test_database_schedule_and_expiration(tmp_path: Path) -> None:
    db = ScreenshotDatabase(tmp_path / "test.db")
    shot_a = tmp_path / "a.png"
    shot_b = tmp_path / "b.png"
    shot_a.write_bytes(b"png-a")
    shot_b.write_bytes(b"png-b")

    base_ts = 1_700_000_000.0
    item_a = db.schedule_file(shot_a, ttl_seconds=900, ttl_label="15 мин", now=base_ts)
    item_b = db.schedule_file(shot_b, ttl_seconds=86400, ttl_label="24 часа", now=base_ts)

    assert db.count() == 2
    assert [i.file_name for i in db.list_all()] == ["a.png", "b.png"]
    assert db.list_expired(now=base_ts + 100) == []
    assert [i.id for i in db.list_expired(now=base_ts + 901)] == [item_a.id]

    updated_a = db.schedule_file(shot_a, ttl_seconds=3600, ttl_label="1 час", now=base_ts)
    assert db.count() == 2
    assert updated_a.delete_at == pytest.approx(base_ts + 3600)

    assert db.remove_by_id(item_b.id) is True
    assert db.count() == 1
    assert db.clear_all() == 1
    assert db.count() == 0


def test_cleanup_engine_sweep_and_retry(tmp_path: Path) -> None:
    db = ScreenshotDatabase(tmp_path / "cleanup.db")
    expired_ok = tmp_path / "expired_ok.png"
    expired_missing = tmp_path / "expired_missing.png"
    expired_locked = tmp_path / "expired_locked.png"
    future_file = tmp_path / "future.png"

    expired_ok.write_bytes(b"ok")
    expired_locked.write_bytes(b"locked")
    future_file.write_bytes(b"future")

    now = 1_700_000_000.0
    db.schedule_file(expired_ok, ttl_seconds=60, ttl_label="15 мин", now=now - 120)
    db.schedule_file(expired_missing, ttl_seconds=60, ttl_label="15 мин", now=now - 120)
    db.schedule_file(expired_locked, ttl_seconds=60, ttl_label="15 мин", now=now - 120)
    db.schedule_file(future_file, ttl_seconds=3600, ttl_label="24 часа", now=now)

    trashed_paths: list[str] = []

    def fake_trash(path_str: str) -> None:
        p = Path(path_str)
        if p.name == "expired_locked.png":
            raise PermissionError("File is locked")
        p.unlink()
        trashed_paths.append(path_str)

    engine = CleanupEngine(db, trash_fn=fake_trash)
    report = engine.run_sweep(now=now)

    assert len(report.trashed) == 1
    assert report.trashed[0].file_name == "expired_ok.png"
    assert not expired_ok.exists()
    assert len(trashed_paths) == 1

    assert len(report.missing) == 1
    assert report.missing[0].file_name == "expired_missing.png"

    assert len(report.failed) == 1
    assert report.failed[0][0].file_name == "expired_locked.png"
    assert db.count() == 2


def test_cleanup_engine_trash_now(tmp_path: Path) -> None:
    db = ScreenshotDatabase(tmp_path / "trash_now.db")
    shot = tmp_path / "instant.png"
    shot.write_bytes(b"data")
    db.schedule_file(shot, ttl_seconds=900, ttl_label="15 мин")

    def fake_trash(path_str: str) -> None:
        Path(path_str).unlink()

    engine = CleanupEngine(db, trash_fn=fake_trash)
    ok, err = engine.trash_now(shot)

    assert ok is True
    assert err is None
    assert not shot.exists()
    assert db.count() == 0


def test_dnd_detection_returns_bool() -> None:
    assert isinstance(is_fullscreen_app_active(), bool)


def test_ocr_missing_file(tmp_path: Path) -> None:
    res_ru = extract_text_from_image(tmp_path / "does_not_exist.png", language="ru")
    assert res_ru.ok is False
    assert res_ru.text == ""
    assert res_ru.error == "Файл скриншота не найден."

    res_en = extract_text_from_image(tmp_path / "does_not_exist.png", language="en")
    assert res_en.ok is False
    assert res_en.text == ""
    assert res_en.error == "Screenshot file not found."


def test_windows_offline_ocr(tmp_path: Path) -> None:
    if sys.platform != "win32":
        pytest.skip("Windows built-in OCR test")
    pytest.importorskip("PIL")
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (520, 120), "white")
    draw = ImageDraw.Draw(img)
    font_path = Path("C:/Windows/Fonts/segoeui.ttf")
    font = ImageFont.truetype(str(font_path), 34) if font_path.exists() else ImageFont.load_default()
    draw.text((20, 30), "Invoice 2026", fill="black", font=font)
    img_path = tmp_path / "ocr_sample.png"
    img.save(img_path)

    res = extract_text_from_image(img_path)
    if not res.ok and (
        os.environ.get("CI")
        or (res.error and "No Windows OCR language packs" in res.error)
    ):
        pytest.skip(f"Windows OCR engine unavailable in CI/Server environment: {res.error}")

    assert res.ok is True, f"OCR failed: {res.error}"
    assert "2026" in res.text


def test_hotkey_parser() -> None:
    pytest.importorskip("PyQt6")
    from app.hotkeys import parse_hotkey_string

    assert parse_hotkey_string("Ctrl+Alt+S") is not None
    assert parse_hotkey_string("Alt+Delete") is not None
    assert parse_hotkey_string("Alt+1") is not None
    assert parse_hotkey_string("InvalidKeyName") is None


def test_candidate_filter_and_file_stability(tmp_path: Path) -> None:
    pytest.importorskip("watchdog")
    from app.watcher import is_candidate_screenshot, wait_until_file_ready

    assert is_candidate_screenshot(Path("Screenshot 2026-12-01.png")) is True
    assert is_candidate_screenshot(Path("capture.JPG")) is True
    assert is_candidate_screenshot(Path(".Screenshot 2026.png")) is False
    assert is_candidate_screenshot(Path("temp.png.tmp")) is False
    assert is_candidate_screenshot(Path("notes.txt")) is False

    img = tmp_path / "ready.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n1234567890")
    assert wait_until_file_ready(img, timeout=1.5, poll_interval=0.05, stable_checks=2) is True

    empty = tmp_path / "empty.png"
    empty.write_bytes(b"")
    assert wait_until_file_ready(empty, timeout=0.2, poll_interval=0.05, stable_checks=2) is False


def test_i18n_and_ttl_english() -> None:
    from app.i18n import format_remaining_time_i18n, tr

    assert format_ttl_label(300, "en") == "5 min"
    assert format_ttl_label(3600, "en") == "1 hour"
    assert format_ttl_label(7200, "en") == "2 hours"
    assert format_ttl_label(86400, "en") == "24 hours"
    assert format_ttl_label(3 * 86400, "en") == "3 days"

    assert format_remaining_time_i18n(3660, "en") == "1h 01m"
    assert format_remaining_time_i18n(90, "en") == "1m 30s"
    assert tr("popup_forever", "ru") == "Навсегда"
    assert tr("popup_forever", "en") == "Forever"


def test_database_extend_item(tmp_path: Path) -> None:
    db = ScreenshotDatabase(tmp_path / "extend.db")
    shot = tmp_path / "shot.png"
    shot.write_bytes(b"img")

    base_ts = 1_700_000_000.0
    item = db.schedule_file(shot, ttl_seconds=900, ttl_label="15 мин", now=base_ts)

    extended = db.extend_item(item.id, delta_seconds=3600, ttl_label="15 мин +1 ч", now=base_ts + 100)
    assert extended is not None
    assert extended.delete_at == pytest.approx(base_ts + 900 + 3600)
    assert extended.ttl_label == "15 мин +1 ч"

    # Extending an already-expired item counts forward from `now`
    future_now = base_ts + 20_000
    re_extended = db.extend_item(item.id, delta_seconds=86400, now=future_now)
    assert re_extended is not None
    assert re_extended.delete_at == pytest.approx(future_now + 86400)
    assert db.extend_item(999999, delta_seconds=3600) is None
