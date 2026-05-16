import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import yt_dlp
import os
import json
import platform
import urllib.request
import io
from pathlib import Path
from PIL import Image

# ─── Платформа и шрифты ───────────────────────────────────────────────────────
_SYSTEM = platform.system()  # "Windows" | "Darwin" | "Linux"

if _SYSTEM == "Darwin":
    FONT = "SF Pro Display"
elif _SYSTEM == "Linux":
    FONT = "Ubuntu"
else:
    FONT = FONT

# ─── Цвета и константы ────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

YT_RED      = "#FF0000"
YT_RED_DIM  = "#CC0000"
TT_PINK     = "#EE1D52"
TT_PINK_DIM = "#C4163F"
BG          = "#0F0F0F"
CARD        = "#181818"
CARD2       = "#242424"
FG          = "#FFFFFF"
FG2         = "#AAAAAA"
FG3         = "#555555"
GREEN       = "#00C853"
ORANGE      = "#FF9100"
SPINNER     = list("⣾⣽⣻⢿⡿⣟⣯⣷")
SETTINGS    = Path.home() / ".ytdownloader_settings.json"


def fmt_size(b):
    if b is None:
        return "—"
    for u in ("B", "KB", "MB", "GB"):
        if b < 1024:
            return f"{b:.1f} {u}"
        b /= 1024
    return f"{b:.1f} TB"


def fmt_speed(s):
    return f"{fmt_size(s)}/с" if s else "—"


def fmt_eta(e):
    if e is None:
        return "—"
    m, s = divmod(int(e), 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def fmt_dur(sec):
    if not sec:
        return "—"
    m, s = divmod(int(sec), 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


# ─── Главное окно ─────────────────────────────────────────────────────────────
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("YT Downloader")
        self.geometry("740x840")
        self.minsize(660, 700)
        self.configure(fg_color=BG)

        # Состояние
        self.video_info   = None
        self.downloading  = False
        self.dl_path      = str(Path.home() / "Downloads")
        self._spin_idx    = 0
        self._spin_active = False
        self.history      = []
        self._cancelled   = False

        self._load_settings()
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Настройки ─────────────────────────────────────────────────────────────
    def _load_settings(self):
        try:
            data = json.loads(SETTINGS.read_text("utf-8"))
            self.dl_path = data.get("dl_path", self.dl_path)
            self.history = data.get("history", [])
        except Exception:
            pass

    def _save_settings(self):
        try:
            SETTINGS.write_text(
                json.dumps({"dl_path": self.dl_path, "history": self.history[-50:]},
                           ensure_ascii=False, indent=2),
                "utf-8",
            )
        except Exception:
            pass

    def _on_close(self):
        self._save_settings()
        self.destroy()

    # ── Построение UI ─────────────────────────────────────────────────────────
    def _build_ui(self):
        self.scroll = ctk.CTkScrollableFrame(self, fg_color=BG,
                                             scrollbar_button_color=CARD2,
                                             scrollbar_button_hover_color="#333")
        self.scroll.pack(fill="both", expand=True)

        self._build_header()
        self._build_url_section()
        self._build_info_section()    # скрыт до загрузки
        self._build_format_section()  # скрыт до загрузки
        self._build_path_section()    # опорный виджет для pack(before=)
        self._build_progress_section()
        self._build_download_btn()
        self._build_history_section()

    # ── Хедер ─────────────────────────────────────────────────────────────────
    def _build_header(self):
        hdr = ctk.CTkFrame(self.scroll, fg_color=CARD, corner_radius=0)
        hdr.pack(fill="x", pady=(0, 24))

        row = ctk.CTkFrame(hdr, fg_color="transparent")
        row.pack(padx=30, pady=18)

        ctk.CTkLabel(row, text="▶", font=(FONT, 26, "bold"),
                     text_color=YT_RED).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(row, text="♪", font=(FONT, 22, "bold"),
                     text_color=TT_PINK).pack(side="left", padx=(0, 12))
        ctk.CTkLabel(row, text="Video Downloader", font=(FONT, 22, "bold"),
                     text_color=FG).pack(side="left")
        ctk.CTkLabel(row, text="  YouTube & TikTok  v1.1", font=(FONT, 11),
                     text_color=FG3).pack(side="left", pady=(7, 0))

    # ── URL ───────────────────────────────────────────────────────────────────
    def _build_url_section(self):
        self._section_lbl("ССЫЛКА  —  YouTube или TikTok")
        card = self._card()

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=14)

        self.url_entry = ctk.CTkEntry(
            row, placeholder_text="https://youtube.com/...  или  https://tiktok.com/...",
            font=(FONT, 13), fg_color=CARD2, border_color=CARD2,
            text_color=FG, placeholder_text_color=FG3,
            height=46, corner_radius=10,
        )
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.url_entry.bind("<Return>", lambda _: self._fetch_info())
        # Ctrl+V: вставить из буфера и сразу найти видео
        self.url_entry.bind("<Control-v>", self._on_ctrl_v)

        ctk.CTkButton(
            row, text="Вставить", width=90, height=46,
            fg_color=CARD2, hover_color="#2e2e2e", text_color=FG2,
            font=(FONT, 12), corner_radius=10,
            command=self._paste_url,
        ).pack(side="left", padx=(0, 8))

        self.fetch_btn = ctk.CTkButton(
            row, text="Найти  ▶", width=110, height=46,
            fg_color=YT_RED, hover_color=YT_RED_DIM, text_color=FG,
            font=(FONT, 12, "bold"), corner_radius=10,
            command=self._fetch_info,
        )
        self.fetch_btn.pack(side="left")

        # Строка статуса под вводом
        self.fetch_status = ctk.CTkLabel(
            card, text="", font=(FONT, 11), text_color=FG3
        )
        self.fetch_status.pack(anchor="w", padx=16, pady=(0, 6))

    # ── Инфо о видео (скрыт изначально) ──────────────────────────────────────
    def _build_info_section(self):
        self.info_card = ctk.CTkFrame(self.scroll, fg_color=CARD, corner_radius=14)
        # не pack — скрыт

        row = ctk.CTkFrame(self.info_card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=14)

        self.thumb_lbl = ctk.CTkLabel(row, text="", width=160, height=90,
                                       fg_color=CARD2, corner_radius=8)
        self.thumb_lbl.pack(side="left", padx=(0, 16))

        col = ctk.CTkFrame(row, fg_color="transparent")
        col.pack(side="left", fill="both", expand=True)

        self.v_title = ctk.CTkLabel(col, text="", font=(FONT, 14, "bold"),
                                     text_color=FG, wraplength=390,
                                     justify="left", anchor="w")
        self.v_title.pack(anchor="w")

        self.v_channel = ctk.CTkLabel(col, text="", font=(FONT, 11),
                                       text_color=FG2, anchor="w")
        self.v_channel.pack(anchor="w", pady=(5, 0))

        self.v_duration = ctk.CTkLabel(col, text="", font=(FONT, 11),
                                        text_color=FG2, anchor="w")
        self.v_duration.pack(anchor="w", pady=(2, 0))

        self.v_views = ctk.CTkLabel(col, text="", font=(FONT, 11),
                                     text_color=FG3, anchor="w")
        self.v_views.pack(anchor="w", pady=(2, 0))

    # ── Формат (скрыт изначально) ─────────────────────────────────────────────
    def _build_format_section(self):
        self.fmt_frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
        # не pack — скрыт

        self._section_lbl("ФОРМАТ И КАЧЕСТВО", parent=self.fmt_frame)
        card = self._card(parent=self.fmt_frame)

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=14)

        # Тип
        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True, padx=(0, 12))
        ctk.CTkLabel(left, text="Тип файла", font=(FONT, 11),
                     text_color=FG2).pack(anchor="w", pady=(0, 5))
        self.type_var = ctk.StringVar(value="Видео (MP4)")
        self.type_menu = ctk.CTkOptionMenu(
            left, variable=self.type_var,
            values=["Видео (MP4)", "Аудио (MP3)", "Аудио (M4A)"],
            fg_color=CARD2, button_color=YT_RED, button_hover_color=YT_RED_DIM,
            text_color=FG, font=(FONT, 12),
            dropdown_fg_color=CARD2, dropdown_text_color=FG,
            corner_radius=10, height=42,
            command=self._on_type_change,
        )
        self.type_menu.pack(fill="x")

        # Качество
        right = ctk.CTkFrame(row, fg_color="transparent")
        right.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(right, text="Качество", font=(FONT, 11),
                     text_color=FG2).pack(anchor="w", pady=(0, 5))
        self.qual_var = ctk.StringVar(value="Лучшее")
        self.qual_menu = ctk.CTkOptionMenu(
            right, variable=self.qual_var,
            values=["Лучшее", "1080p", "720p", "480p", "360p", "240p"],
            fg_color=CARD2, button_color=YT_RED, button_hover_color=YT_RED_DIM,
            text_color=FG, font=(FONT, 12),
            dropdown_fg_color=CARD2, dropdown_text_color=FG,
            corner_radius=10, height=42,
        )
        self.qual_menu.pack(fill="x")

    # ── Папка сохранения ──────────────────────────────────────────────────────
    def _build_path_section(self):
        self._section_lbl("ПАПКА СОХРАНЕНИЯ")
        self.path_card = self._card()  # сохраняем как якорь для pack(before=)

        row = ctk.CTkFrame(self.path_card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=14)

        self.path_lbl = ctk.CTkLabel(
            row, text=self._trim_path(self.dl_path),
            font=(FONT, 12), text_color=FG2, anchor="w",
        )
        self.path_lbl.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkButton(
            row, text="Выбрать", width=100, height=38,
            fg_color=CARD2, hover_color="#2e2e2e", text_color=FG2,
            font=(FONT, 12), corner_radius=10,
            command=self._browse_path,
        ).pack(side="right")

    # ── Прогресс (скрыт изначально) ───────────────────────────────────────────
    def _build_progress_section(self):
        self.prog_card = ctk.CTkFrame(self.scroll, fg_color=CARD, corner_radius=14)
        # не pack — скрыт

        inner = ctk.CTkFrame(self.prog_card, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=14)

        # Строка статус + %
        sr = ctk.CTkFrame(inner, fg_color="transparent")
        sr.pack(fill="x", pady=(0, 8))

        self.status_lbl = ctk.CTkLabel(sr, text="", font=(FONT, 12, "bold"),
                                        text_color=FG)
        self.status_lbl.pack(side="left")

        self.pct_lbl = ctk.CTkLabel(sr, text="", font=(FONT, 12, "bold"),
                                     text_color=YT_RED)
        self.pct_lbl.pack(side="right")

        # Прогресс-бар
        self.prog_bar = ctk.CTkProgressBar(
            inner, height=8, corner_radius=4,
            fg_color=CARD2, progress_color=YT_RED,
        )
        self.prog_bar.pack(fill="x", pady=(0, 8))
        self.prog_bar.set(0)

        # Статистика
        stats = ctk.CTkFrame(inner, fg_color="transparent")
        stats.pack(fill="x")

        self.speed_lbl = ctk.CTkLabel(stats, text="", font=(FONT, 11),
                                       text_color=FG3)
        self.speed_lbl.pack(side="left")

        self.size_lbl = ctk.CTkLabel(stats, text="", font=(FONT, 11),
                                      text_color=FG3)
        self.size_lbl.pack(side="right", padx=(0, 20))

        self.eta_lbl = ctk.CTkLabel(stats, text="", font=(FONT, 11),
                                     text_color=FG3)
        self.eta_lbl.pack(side="right")

    # ── Кнопка Скачать ────────────────────────────────────────────────────────
    def _build_download_btn(self):
        self.dl_btn = ctk.CTkButton(
            self.scroll, text="Скачать видео", height=54,
            fg_color=YT_RED, hover_color=YT_RED_DIM, text_color=FG,
            font=(FONT, 15, "bold"), corner_radius=14,
            command=self._toggle_download,
        )
        self.dl_btn.pack(fill="x", padx=20, pady=(0, 28))

    # ── История ───────────────────────────────────────────────────────────────
    def _build_history_section(self):
        self._section_lbl("ИСТОРИЯ ЗАГРУЗОК")
        self.hist_card = self._card()

        self.hist_inner = ctk.CTkFrame(self.hist_card, fg_color="transparent")
        self.hist_inner.pack(fill="x", padx=12, pady=10)

        self._refresh_history()

    # ── Вспомогательные методы построения ─────────────────────────────────────
    def _section_lbl(self, text, parent=None):
        p = parent or self.scroll
        ctk.CTkLabel(p, text=text, font=(FONT, 10, "bold"),
                     text_color=FG3).pack(anchor="w", padx=30, pady=(0, 6))

    def _card(self, parent=None):
        p = parent or self.scroll
        f = ctk.CTkFrame(p, fg_color=CARD, corner_radius=14)
        f.pack(fill="x", padx=20, pady=(0, 20))
        return f

    @staticmethod
    def _trim_path(p, maxlen=55):
        return ("..." + p[-(maxlen - 3):]) if len(p) > maxlen else p

    # ── Действия ──────────────────────────────────────────────────────────────
    def _on_ctrl_v(self, event):
        """Ctrl+V: вставить ссылку и сразу запустить поиск."""
        try:
            clip = self.clipboard_get().strip()
            self.url_entry.delete(0, "end")
            self.url_entry.insert(0, clip)
            self.after(50, self._fetch_info)
        except Exception:
            pass
        return "break"  # отменяем стандартное поведение Ctrl+V

    def _paste_url(self):
        try:
            clip = self.clipboard_get().strip()
            self.url_entry.delete(0, "end")
            self.url_entry.insert(0, clip)
            self._fetch_info()
        except Exception:
            pass

    def _browse_path(self):
        p = filedialog.askdirectory(initialdir=self.dl_path)
        if p:
            self.dl_path = p
            self.path_lbl.configure(text=self._trim_path(p))
            self._save_settings()

    def _on_type_change(self, val):
        if "Аудио" in val:
            self.qual_menu.configure(state="disabled")
            self.qual_var.set("Лучшее")
        else:
            self.qual_menu.configure(state="normal")

    # ── Получение информации о видео ──────────────────────────────────────────
    def _fetch_info(self):
        url = self.url_entry.get().strip()
        if not url:
            return
        self.fetch_btn.configure(state="disabled", text="...")
        self.fetch_status.configure(text="Получаем информацию...", text_color=FG3)
        self._start_spinner_label(self.fetch_status)
        threading.Thread(target=self._fetch_thread, args=(url,), daemon=True).start()

    def _fetch_thread(self, url):
        try:
            opts = {"quiet": True, "no_warnings": True, "skip_download": True,
                    "extract_flat": False}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
            self.video_info = info
            self.after(0, self._on_info_loaded, info)
        except Exception as e:
            self.after(0, self._on_info_error, str(e))

    @staticmethod
    def _detect_platform(info):
        extractor = (info.get("extractor_key") or info.get("extractor") or "").lower()
        if "tiktok" in extractor:
            return "tiktok"
        return "youtube"

    def _on_info_loaded(self, info):
        self._stop_spinner()
        self.fetch_btn.configure(state="normal", text="Найти  ▶")
        self.fetch_status.configure(text="✓  Видео найдено", text_color=GREEN)

        # Определяем платформу и выбираем цвет акцента
        platform = self._detect_platform(info)
        if platform == "tiktok":
            accent     = TT_PINK
            accent_dim = TT_PINK_DIM
            ch_icon    = "♪"
        else:
            accent     = YT_RED
            accent_dim = YT_RED_DIM
            ch_icon    = "📺"

        # Перекрашиваем акцентные элементы под платформу
        self.dl_btn.configure(fg_color=accent, hover_color=accent_dim)
        self.fetch_btn.configure(fg_color=accent, hover_color=accent_dim)
        self.pct_lbl.configure(text_color=accent)
        self.prog_bar.configure(progress_color=accent)

        # Показываем карточку инфо и формат ПЕРЕД секцией пути
        if not self.info_card.winfo_ismapped():
            self.info_card.pack(fill="x", padx=20, pady=(0, 20),
                                before=self.path_card)
        if not self.fmt_frame.winfo_ismapped():
            self.fmt_frame.pack(fill="x", padx=0, pady=0,
                                before=self.path_card)

        # Заполняем данные
        title = info.get("title", "Неизвестно")
        self.v_title.configure(text=title if len(title) <= 70 else title[:67] + "…")

        channel = info.get("uploader") or info.get("channel") or info.get("creator", "")
        self.v_channel.configure(text=f"{ch_icon}  {channel}")
        self.v_duration.configure(text=f"⏱  {fmt_dur(info.get('duration'))}")

        views = info.get("view_count")
        self.v_views.configure(
            text=(f"👁  {views:,} просмотров" if views else "")
        )

        thumb = info.get("thumbnail")
        if thumb:
            threading.Thread(target=self._load_thumb, args=(thumb,), daemon=True).start()

    def _on_info_error(self, msg):
        self._stop_spinner()
        self.fetch_btn.configure(state="normal", text="Найти  ▶")
        self.fetch_status.configure(text="✗  Не удалось загрузить", text_color="#FF4444")
        messagebox.showerror("Ошибка", f"Не удалось получить информацию о видео.\n\n{msg[:300]}")

    def _load_thumb(self, url):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as r:
                data = r.read()
            img = Image.open(io.BytesIO(data)).resize((160, 90), Image.LANCZOS)
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(160, 90))
            self.after(0, lambda: self.thumb_lbl.configure(image=ctk_img, text=""))
            self.thumb_lbl._ctk_image = ctk_img  # защита от GC
        except Exception:
            pass

    # ── Загрузка ──────────────────────────────────────────────────────────────
    def _toggle_download(self):
        if self.downloading:
            self._cancel()
        else:
            self._start_download()

    def _start_download(self):
        if not self.video_info:
            messagebox.showwarning("Внимание", "Сначала найдите видео по ссылке.")
            return

        self.downloading  = True
        self._cancelled   = False

        self.dl_btn.configure(text="◼  Остановить", fg_color="#3a3a3a",
                              hover_color="#444444")

        # Показываем прогресс перед кнопкой
        if not self.prog_card.winfo_ismapped():
            self.prog_card.pack(fill="x", padx=20, pady=(0, 20),
                                before=self.dl_btn)

        self.prog_bar.set(0)
        self.pct_lbl.configure(text="0%", text_color=YT_RED)
        self.status_lbl.configure(text="", text_color=FG)
        self.speed_lbl.configure(text="")
        self.eta_lbl.configure(text="")
        self.size_lbl.configure(text="")

        self._start_spinner_label(self.status_lbl, prefix="Загрузка")

        threading.Thread(target=self._download_thread, daemon=True).start()

    def _cancel(self):
        self._cancelled  = True
        self.downloading = False
        self._stop_spinner()
        self.dl_btn.configure(text="Скачать видео", fg_color=YT_RED,
                              hover_color=YT_RED_DIM)
        self.status_lbl.configure(text="Отменено", text_color=ORANGE)
        self.after(2000, lambda: self.status_lbl.configure(text="", text_color=FG))

    def _download_thread(self):
        fmt_str, ext, post = self._get_ydl_format()
        url = self.video_info.get("webpage_url") or self.url_entry.get().strip()

        opts = {
            "format": fmt_str,
            "outtmpl": os.path.join(self.dl_path, "%(title)s.%(ext)s"),
            "merge_output_format": ext if ext == "mp4" else None,
            "noplaylist": True,
            "progress_hooks": [self._progress_hook],
            "postprocessors": post,
            "quiet": True,
            "no_warnings": True,
        }
        # убираем None
        opts = {k: v for k, v in opts.items() if v is not None}

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            if not self._cancelled:
                self.after(0, self._on_done, ext)
        except Exception as e:
            if not self._cancelled:
                self.after(0, self._on_error, str(e))

    def _get_ydl_format(self):
        t = self.type_var.get()
        q = self.qual_var.get()

        if "MP3" in t:
            return ("bestaudio/best", "mp3",
                    [{"key": "FFmpegExtractAudio",
                      "preferredcodec": "mp3", "preferredquality": "192"}])
        if "M4A" in t:
            return ("bestaudio[ext=m4a]/bestaudio/best", "m4a",
                    [{"key": "FFmpegExtractAudio", "preferredcodec": "m4a"}])

        qmap = {
            "Лучшее": "bestvideo+bestaudio/best",
            "1080p":  "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
            "720p":   "bestvideo[height<=720]+bestaudio/best[height<=720]",
            "480p":   "bestvideo[height<=480]+bestaudio/best[height<=480]",
            "360p":   "bestvideo[height<=360]+bestaudio/best[height<=360]",
            "240p":   "bestvideo[height<=240]+bestaudio/best[height<=240]",
        }
        return (qmap.get(q, "bestvideo+bestaudio/best"), "mp4", [])

    def _progress_hook(self, d):
        if self._cancelled:
            raise Exception("Загрузка отменена пользователем")

        status = d.get("status")
        if status == "downloading":
            dl   = d.get("downloaded_bytes", 0)
            tot  = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            pct  = (dl / tot * 100) if tot else 0
            self.after(0, self._upd_progress,
                       pct, d.get("speed"), d.get("eta"), dl, tot)
        elif status == "finished":
            self.after(0, self._on_postprocess)

    def _upd_progress(self, pct, speed, eta, dl, tot):
        self._stop_spinner()
        self.prog_bar.set(pct / 100)
        self.pct_lbl.configure(text=f"{pct:.0f}%")
        self.status_lbl.configure(text="Загрузка...", text_color=FG)
        self.speed_lbl.configure(text=f"⚡ {fmt_speed(speed)}")
        self.eta_lbl.configure(text=f"⏱ осталось: {fmt_eta(eta)}")
        if tot:
            self.size_lbl.configure(text=f"{fmt_size(dl)} / {fmt_size(tot)}")

    def _on_postprocess(self):
        self._stop_spinner()
        self.prog_bar.set(1.0)
        self.pct_lbl.configure(text="100%")
        self.status_lbl.configure(text="Обработка...", text_color=ORANGE)

    def _on_done(self, ext):
        self.downloading = False
        self._stop_spinner()
        self.prog_bar.set(1.0)
        self.pct_lbl.configure(text="100%", text_color=GREEN)
        self.status_lbl.configure(text="✓  Готово!", text_color=GREEN)
        self.dl_btn.configure(text="Скачать видео", fg_color=YT_RED,
                              hover_color=YT_RED_DIM)

        title = self.video_info.get("title", "Неизвестное видео")
        self.history.append({"title": title, "format": ext.upper()})
        self._save_settings()
        self._refresh_history()

        self.after(3500, lambda: [
            self.status_lbl.configure(text="", text_color=FG),
            self.pct_lbl.configure(text_color=YT_RED),
        ])

    def _on_error(self, msg):
        self.downloading = False
        self._stop_spinner()
        self.status_lbl.configure(text="✗  Ошибка", text_color="#FF4444")
        self.dl_btn.configure(text="Скачать видео", fg_color=YT_RED,
                              hover_color=YT_RED_DIM)
        messagebox.showerror("Ошибка загрузки",
                             f"Не удалось скачать видео.\n\n{msg[:400]}")
        self.after(3000, lambda: self.status_lbl.configure(text="", text_color=FG))

    # ── История ───────────────────────────────────────────────────────────────
    def _refresh_history(self):
        for w in self.hist_inner.winfo_children():
            w.destroy()

        if not self.history:
            ctk.CTkLabel(self.hist_inner, text="Загрузок пока нет",
                         font=(FONT, 12), text_color=FG3).pack(pady=8)
            return

        for item in reversed(self.history[-12:]):
            row = ctk.CTkFrame(self.hist_inner, fg_color=CARD2, corner_radius=8)
            row.pack(fill="x", pady=2)

            inner = ctk.CTkFrame(row, fg_color="transparent")
            inner.pack(fill="x", padx=12, pady=7)

            ctk.CTkLabel(inner, text="✓", font=(FONT, 13, "bold"),
                         text_color=GREEN, width=20).pack(side="left", padx=(0, 8))

            t = item.get("title", "Неизвестное видео")
            t = (t[:54] + "…") if len(t) > 55 else t
            ctk.CTkLabel(inner, text=t, font=(FONT, 12),
                         text_color=FG, anchor="w").pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(inner, text=item.get("format", ""),
                         font=(FONT, 10), text_color=FG3).pack(side="right")

    # ── Спиннер ───────────────────────────────────────────────────────────────
    def _start_spinner_label(self, label, prefix=""):
        self._spin_active = True
        self._spin_label  = label
        self._spin_prefix = prefix
        self._spin_idx    = 0
        self._tick_spinner()

    def _stop_spinner(self):
        self._spin_active = False

    def _tick_spinner(self):
        if not self._spin_active:
            return
        ch = SPINNER[self._spin_idx % len(SPINNER)]
        self._spin_idx += 1
        txt = f"{ch}  {self._spin_prefix}…" if self._spin_prefix else ch
        try:
            self._spin_label.configure(text=txt)
        except Exception:
            self._spin_active = False
            return
        self.after(90, self._tick_spinner)


# ─── Запуск ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    App().mainloop()
