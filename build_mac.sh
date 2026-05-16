#!/bin/bash
# ═══════════════════════════════════════════════════
#  Video Downloader — macOS Build Script
#  Requires: Python 3.10+, pip, Homebrew (optional)
# ═══════════════════════════════════════════════════
set -e

echo ""
echo "==================================="
echo "  Video Downloader - macOS Build"
echo "==================================="
echo ""

APP_NAME="Video Downloader"
DIST_DIR="dist_mac"
BUILD_DIR="build_mac"

# ── 1. Зависимости ────────────────────────────────
echo "[1/5] Installing Python dependencies..."
pip3 install -r requirements.txt pyinstaller --quiet
echo "[OK] Dependencies ready."

# ── 2. ffmpeg (опционально, через Homebrew) ───────
echo ""
echo "[2/5] Checking ffmpeg..."
if command -v ffmpeg &>/dev/null; then
    echo "[OK] ffmpeg found: $(ffmpeg -version 2>&1 | head -1)"
else
    echo "[!]  ffmpeg not found."
    echo "     Install via Homebrew:  brew install ffmpeg"
    echo "     HD quality (720p+) will not work without it."
fi

# ── 3. Иконки ─────────────────────────────────────
echo ""
echo "[3/5] Generating icons..."
python3 create_icon.py

# .icns нужен для macOS .app
ICON_FLAG=""
if [ -f "assets/icon.icns" ]; then
    ICON_FLAG="--icon=assets/icon.icns"
elif [ -f "assets/icon.png" ]; then
    ICON_FLAG="--icon=assets/icon.png"
fi

# ── 4. PyInstaller → .app bundle ──────────────────
echo ""
echo "[4/5] Building .app with PyInstaller..."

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

echo "[OK] Built: $DIST_DIR/$APP_NAME.app"

# ── 5. DMG (если установлен create-dmg) ──────────
echo ""
echo "[5/5] Creating DMG installer..."

if command -v create-dmg &>/dev/null; then
    DMG_PATH="$DIST_DIR/VideoDownloader.dmg"
    create-dmg \
        --volname "$APP_NAME" \
        --volicon "assets/icon.icns" \
        --window-size 560 340 \
        --icon-size 100 \
        --icon "$APP_NAME.app" 140 170 \
        --hide-extension "$APP_NAME.app" \
        --app-drop-link 420 170 \
        "$DMG_PATH" \
        "$DIST_DIR/$APP_NAME.app"
    echo "[OK] Installer: $DMG_PATH"
else
    echo "[!]  create-dmg not found — DMG skipped."
    echo "     Install:  brew install create-dmg"
    echo "     Or package the .app manually."
fi

echo ""
echo "==================================="
echo " Done!  $DIST_DIR/$APP_NAME.app"
echo "==================================="
