#!/bin/bash
# ═══════════════════════════════════════════════════
#  Video Downloader — Linux Build Script
#  Tested on: Ubuntu 22.04+, Debian 12+, Fedora 38+
#  Requires: Python 3.10+, pip, tkinter
# ═══════════════════════════════════════════════════
set -e

echo ""
echo "==================================="
echo "  Video Downloader - Linux Build"
echo "==================================="
echo ""

APP_NAME="Video Downloader"
DIST_DIR="dist_linux"
BUILD_DIR="build_linux"

# ── 1. Системные зависимости ──────────────────────
echo "[1/5] Checking system dependencies..."

# tkinter (нужен для CustomTkinter)
if python3 -c "import tkinter" 2>/dev/null; then
    echo "[OK] tkinter found."
else
    echo "[!]  tkinter not found. Installing..."
    if command -v apt-get &>/dev/null; then
        sudo apt-get install -y python3-tk
    elif command -v dnf &>/dev/null; then
        sudo dnf install -y python3-tkinter
    elif command -v pacman &>/dev/null; then
        sudo pacman -S --noconfirm tk
    else
        echo "[ERROR] Cannot install tkinter. Install manually and re-run."
        exit 1
    fi
fi

# ── 2. Python-зависимости ─────────────────────────
echo ""
echo "[2/5] Installing Python dependencies..."
pip3 install -r requirements.txt pyinstaller --quiet
echo "[OK] Dependencies ready."

# ── 3. ffmpeg ─────────────────────────────────────
echo ""
echo "[3/5] Checking ffmpeg..."
if command -v ffmpeg &>/dev/null; then
    echo "[OK] ffmpeg: $(ffmpeg -version 2>&1 | head -1)"
else
    echo "[!]  ffmpeg not found — HD quality (720p+) will not work."
    if command -v apt-get &>/dev/null; then
        echo "     Install: sudo apt-get install ffmpeg"
    elif command -v dnf &>/dev/null; then
        echo "     Install: sudo dnf install ffmpeg"
    elif command -v pacman &>/dev/null; then
        echo "     Install: sudo pacman -S ffmpeg"
    fi
fi

# ── 4. Иконки ─────────────────────────────────────
echo ""
echo "[4/5] Generating icons..."
python3 create_icon.py

ICON_FLAG=""
if [ -f "assets/icon.png" ]; then
    ICON_FLAG="--icon=assets/icon.png"
fi

# ── 5. PyInstaller → исполняемый файл ─────────────
echo ""
echo "[5/5] Building executable with PyInstaller..."

pyinstaller \
    --name "$APP_NAME" \
    --windowed \
    --noconfirm \
    $ICON_FLAG \
    --add-data "assets:assets" \
    --hidden-import customtkinter \
    --hidden-import PIL \
    --hidden-import yt_dlp \
    --distpath "$DIST_DIR" \
    --workpath "$BUILD_DIR" \
    main.py

echo "[OK] Built: $DIST_DIR/$APP_NAME"

# ── Опционально: создать .desktop файл ───────────
DESKTOP_FILE="$DIST_DIR/video-downloader.desktop"
cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Video Downloader
Comment=Download videos from YouTube, TikTok, Instagram and more
Exec=$(pwd)/$DIST_DIR/$APP_NAME/$APP_NAME
Icon=$(pwd)/assets/icon.png
Terminal=false
Categories=Network;Video;
Keywords=youtube;tiktok;download;video;
EOF

echo "[OK] Desktop entry: $DESKTOP_FILE"
echo "     To install system-wide:"
echo "     sudo cp '$DESKTOP_FILE' /usr/share/applications/"
echo "     sudo cp assets/icon.png /usr/share/icons/video-downloader.png"

echo ""
echo "==================================="
echo " Done!  $DIST_DIR/$APP_NAME/$APP_NAME"
echo "==================================="
