<div align="center">

# 🎬 Video Downloader

**Скачивай видео с YouTube, TikTok, Instagram, Rutube и 1000+ других сайтов**

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)](https://python.org)
[![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D4?logo=windows&logoColor=white)](https://github.com/Matosik/video-downloader/releases)
[![macOS](https://img.shields.io/badge/macOS-12+-lightgrey?logo=apple&logoColor=white)](https://github.com/Matosik/video-downloader/releases)
[![Linux](https://img.shields.io/badge/Linux-Ubuntu%20%2F%20Fedora%20%2F%20Arch-orange?logo=linux&logoColor=white)](https://github.com/Matosik/video-downloader/releases)
[![yt-dlp](https://img.shields.io/badge/powered%20by-yt--dlp-red)](https://github.com/yt-dlp/yt-dlp)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

</div>

---

## ✨ Возможности

- 🎥 **Скачивание видео** в качестве до **1080p** (MP4)
- 🎵 **Извлечение аудио** в форматах **MP3** и **M4A**
- 🌐 **Поддержка 1000+ сайтов** — YouTube, TikTok, Instagram, Rutube, VK, Twitter/X, Twitch, Vimeo и многих других
- 📊 **Прогресс в реальном времени** — скорость, размер файла, оставшееся время
- 🖼️ **Предпросмотр** — обложка, название, канал, длительность, просмотры
- 🎨 **Адаптивный тёмный интерфейс** — красный акцент для YouTube, розовый для TikTok
- ⌨️ **Ctrl+V** — вставил ссылку, поиск запускается автоматически
- 📁 **Выбор папки** для сохранения
- 📋 **История** последних загрузок
- 💻 **Windows, macOS, Linux** — один и тот же исходный код

---

## 🖥️ Поддерживаемые платформы

| Платформа | Версия | Установщик |
|-----------|--------|-----------|
| Windows | 10 / 11 | `.exe` (Inno Setup) |
| macOS | 12 Monterey+ | `.app` + `.dmg` |
| Linux | Ubuntu 22.04+ / Fedora 38+ / Arch | Бинарник + `.desktop` |

---

## 🌐 Поддерживаемые сайты

| Сайт | Видео | Аудио |
|------|-------|-------|
| YouTube | ✅ до 1080p | ✅ |
| TikTok | ✅ | ✅ |
| Instagram | ✅ Reels / Posts | ✅ |
| Rutube | ✅ | ✅ |
| VK Видео | ✅ | ✅ |
| Twitter / X | ✅ | ✅ |
| Twitch | ✅ VOD / Clips | ✅ |
| Vimeo | ✅ | ✅ |
| Dailymotion | ✅ | ✅ |
| Pinterest | ✅ | ✅ |
| Reddit | ✅ | ✅ |
| И ещё 1000+ сайтов | ✅ | ✅ |

> Полный список: [yt-dlp supported sites](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)

---

## 📥 Установка (для пользователей)

Скачай готовый файл из раздела [**Releases**](../../releases/latest):

### 🪟 Windows

1. Скачай **`VideoDownloader_Setup.exe`**
2. Запусти установщик → ярлык появится на рабочем столе

### 🍎 macOS

1. Скачай **`VideoDownloader.dmg`**
2. Открой `.dmg`, перетащи иконку в папку **Applications**
3. При первом запуске: **ПКМ → Открыть** (обход Gatekeeper)

### 🐧 Linux

```bash
# Скачай и распакуй архив
tar -xzf VideoDownloader_linux.tar.gz
cd "Video Downloader"

# Запусти
./"Video Downloader"

# Установи ярлык в меню (опционально)
sudo cp video-downloader.desktop /usr/share/applications/
```

> **Важно:** Для скачивания видео в качестве 720p и выше требуется **ffmpeg**.
> - Windows: положи `ffmpeg.exe` рядом с приложением или добавь в PATH
> - macOS: `brew install ffmpeg`
> - Linux: `sudo apt install ffmpeg` / `sudo dnf install ffmpeg`

---

## 🔨 Сборка из исходников

### Требования

| Инструмент | Windows | macOS | Linux |
|-----------|---------|-------|-------|
| Python 3.10+ | [python.org](https://python.org/downloads/) | `brew install python` | `sudo apt install python3` |
| ffmpeg | [ffmpeg.org](https://ffmpeg.org/download.html) | `brew install ffmpeg` | `sudo apt install ffmpeg` |
| Сборщик | [Inno Setup 6](https://jrsoftware.org/isdl.php) | `brew install create-dmg` | — |

### Клонирование и запуск

```bash
git clone https://github.com/Matosik/video-downloader.git
cd video-downloader

pip install -r requirements.txt

python main.py        # или python3 на macOS/Linux
```

### Сборка нативного пакета

```bash
# Windows
build.bat

# macOS
chmod +x build_mac.sh && ./build_mac.sh

# Linux
chmod +x build_linux.sh && ./build_linux.sh
```

### Структура проекта

```
video-downloader/
├── main.py              # Приложение (работает на всех ОС)
├── create_icon.py       # Генерация .ico / .icns / .png
├── requirements.txt     # Python-зависимости
├── build.bat            # Сборка под Windows
├── build_mac.sh         # Сборка под macOS (.app + .dmg)
├── build_linux.sh       # Сборка под Linux (бинарник + .desktop)
├── installer.iss        # Конфигурация Inno Setup (Windows)
└── assets/
    ├── icon.ico         # Windows
    ├── icon.icns        # macOS
    └── icon.png         # Linux / универсальная
```

---

## 🛠️ Технологии

| Компонент | Технология |
|-----------|-----------|
| UI | [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) |
| Загрузка видео | [yt-dlp](https://github.com/yt-dlp/yt-dlp) |
| Изображения | [Pillow](https://python-pillow.org/) |
| Сборка | [PyInstaller](https://pyinstaller.org/) |
| Windows-установщик | [Inno Setup 6](https://jrsoftware.org/isinfo.php) |
| macOS-установщик | [create-dmg](https://github.com/create-dmg/create-dmg) |

---

## ⚠️ Дисклеймер

Приложение создано исключительно в образовательных целях. Скачивай только тот контент, на который у тебя есть право, или который явно разрешён правообладателем. Уважай авторские права.

---

## 📄 Лицензия

[MIT](LICENSE) © 2025 — свободно используй, модифицируй и распространяй.

---

<div align="center">

Сделано с ❤️ на Python &nbsp;·&nbsp; [Сообщить об ошибке](../../issues) &nbsp;·&nbsp; [Предложить функцию](../../issues)

⭐ Если проект полезен — поставь звезду!

</div>
