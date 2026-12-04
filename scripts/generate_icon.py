"""Generate multi-resolution Windows .ico from the app's programmatic Qt icon."""

from __future__ import annotations

import os
import sys
from io import BytesIO
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image
from PyQt6.QtCore import QBuffer, QIODevice
from PyQt6.QtGui import QGuiApplication

from app.ui.icons import _render_icon_pixmap


def generate_ico(output_path: Path) -> Path:
    """Render 16..256px PNG layers and pack them into a crisp multi-size .ico file."""
    app = QGuiApplication.instance() or QGuiApplication([])
    sizes = [16, 24, 32, 48, 64, 128, 256]
    pil_images: list[Image.Image] = []

    for sz in sizes:
        pixmap = _render_icon_pixmap(sz, badge_count=0)
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        pixmap.save(buf, "PNG")
        raw_bytes = bytes(buf.data())
        buf.close()
        pil_images.append(Image.open(BytesIO(raw_bytes)).convert("RGBA"))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Save largest frame as primary and embed all sizes cleanly
    pil_images[-1].save(
        output_path,
        format="ICO",
        sizes=[(sz, sz) for sz in sizes],
        append_images=pil_images[:-1],
    )
    return output_path


if __name__ == "__main__":
    out = generate_ico(ROOT / "assets" / "app_icon.ico")
    print(f"Generated icon: {out} ({out.stat().st_size} bytes)")
