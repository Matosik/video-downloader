"""
Генерирует иконки приложения для всех платформ:
  assets/icon.ico   — Windows
  assets/icon.png   — Linux / универсальная
  assets/icon.icns  — macOS (только если запускать на macOS через iconutil)
"""
import os
import platform
import struct
import zlib
from pathlib import Path
from PIL import Image, ImageDraw

SIZES = [16, 32, 48, 64, 128, 256]
ASSETS = Path("assets")
ASSETS.mkdir(exist_ok=True)


def make_frame(size: int) -> Image.Image:
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Тёмный круг-фон
    pad = max(1, size // 12)
    draw.ellipse([pad, pad, size - pad, size - pad], fill=(24, 24, 24, 255))

    # Красный треугольник-плей
    cx, cy = size / 2, size / 2
    r = size * 0.28
    pts = [
        (cx - r * 0.75, cy - r),
        (cx - r * 0.75, cy + r),
        (cx + r,        cy),
    ]
    draw.polygon(pts, fill=(255, 0, 0, 255))
    return img


frames = [make_frame(s) for s in SIZES]

# ── Windows .ico ──────────────────────────────────────────────────────────────
ico_path = ASSETS / "icon.ico"
frames[0].save(
    ico_path,
    format="ICO",
    sizes=[(s, s) for s in SIZES],
    append_images=frames[1:],
)
print(f"[OK] Windows  ->{ico_path}")

# ── Linux / universal .png (256×256) ─────────────────────────────────────────
png_path = ASSETS / "icon.png"
frames[-1].save(png_path, format="PNG")
print(f"[OK] Linux    ->{png_path}")

# ── macOS .icns ───────────────────────────────────────────────────────────────
icns_path = ASSETS / "icon.icns"

if platform.system() == "Darwin":
    # На macOS используем iconutil (встроен в систему)
    import subprocess, shutil, tempfile

    iconset = Path(tempfile.mkdtemp()) / "icon.iconset"
    iconset.mkdir()

    ICNS_SIZES = {
        "icon_16x16.png":      16,
        "icon_16x16@2x.png":   32,
        "icon_32x32.png":      32,
        "icon_32x32@2x.png":   64,
        "icon_128x128.png":    128,
        "icon_128x128@2x.png": 256,
        "icon_256x256.png":    256,
    }
    for name, sz in ICNS_SIZES.items():
        make_frame(sz).save(iconset / name, format="PNG")

    result = subprocess.run(
        ["iconutil", "-c", "icns", str(iconset), "-o", str(icns_path)],
        capture_output=True,
    )
    shutil.rmtree(iconset.parent, ignore_errors=True)

    if result.returncode == 0:
        print(f"[OK] macOS    ->{icns_path}")
    else:
        print(f"[!!] macOS icns failed: {result.stderr.decode()}")
else:
    # На Windows/Linux: собираем .icns вручную (минимальный формат)
    # Поддерживаем только ic07 (128) и ic08 (256) — достаточно для PyInstaller
    import io as _io

    def _png_bytes(frame: Image.Image) -> bytes:
        buf = _io.BytesIO()
        frame.save(buf, format="PNG")
        return buf.getvalue()

    entries = [
        (b"ic07", _png_bytes(make_frame(128))),
        (b"ic08", _png_bytes(make_frame(256))),
        (b"ic09", _png_bytes(make_frame(512))),
    ]

    total_size = 8  # header
    for _, data in entries:
        total_size += 8 + len(data)

    with open(icns_path, "wb") as f:
        f.write(b"icns")
        f.write(struct.pack(">I", total_size))
        for tag, data in entries:
            f.write(tag)
            f.write(struct.pack(">I", 8 + len(data)))
            f.write(data)

    print(f"[OK] macOS    ->{icns_path}  (cross-compiled)")
