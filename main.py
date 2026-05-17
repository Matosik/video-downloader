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
from datetime import datetime, date, timedelta
from pathlib import Path
from PIL import Image
from collections import defaultdict

# ─── Платформа и шрифты ───────────────────────────────────────────────────────
_SYSTEM = platform.system()
if   _SYSTEM == "Darwin": FONT = "SF Pro Display"
elif _SYSTEM == "Linux":  FONT = "Ubuntu"
else:                     FONT = "Segoe UI"

# ─── Цвета ────────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

YT_RED      = "#FF0000";  YT_RED_DIM  = "#CC0000"
TT_PINK     = "#EE1D52";  TT_PINK_DIM = "#C4163F"
BG          = "#0F0F0F";  CARD        = "#181818"
CARD2       = "#242424";  FG          = "#FFFFFF"
FG2         = "#AAAAAA";  FG3         = "#555555"
GREEN       = "#00C853";  ORANGE      = "#FF9100"
BLUE        = "#2979FF";  PURPLE      = "#9C27B0"
SPINNER     = list("⣾⣽⣻⢿⡿⣟⣯⣷")
SETTINGS    = Path.home() / ".ytdownloader_settings.json"

PLATFORMS = {
    "youtube":     (YT_RED,   "YouTube"),
    "tiktok":      (TT_PINK,  "TikTok"),
    "instagram":   ("#E1306C","Instagram"),
    "twitter":     ("#1DA1F2","Twitter / X"),
    "vk":          ("#4C75A3","VK Видео"),
    "twitch":      ("#9146FF","Twitch"),
    "vimeo":       ("#1AB7EA","Vimeo"),
    "rutube":      ("#FF6B00","Rutube"),
    "dailymotion": ("#0F87FA","Dailymotion"),
    "reddit":      ("#FF4500","Reddit"),
    "pinterest":   ("#E60023","Pinterest"),
    "other":       ("#888888","Другие сайты"),
}

# ─── Утилиты ──────────────────────────────────────────────────────────────────
def fmt_size(b):
    if not b: return "—"
    for u in ("B", "KB", "MB", "GB"):
        if b < 1024: return f"{b:.1f} {u}"
        b /= 1024
    return f"{b:.1f} TB"

def fmt_speed(s):  return f"{fmt_size(s)}/с" if s else "—"

def fmt_eta(e):
    if e is None: return "—"
    m, s = divmod(int(e), 60); h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"

def fmt_dur(sec):
    if not sec: return "—"
    m, s = divmod(int(sec), 60); h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"

def detect_platform(info):
    ext = (info.get("extractor_key") or info.get("extractor") or "").lower()
    for key in PLATFORMS:
        if key in ext: return key
    return "other"


# ══════════════════════════════════════════════════════════════════════════════
#  App
# ══════════════════════════════════════════════════════════════════════════════
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Video Downloader")
        self.geometry("840x940")
        self.minsize(720, 740)
        self.configure(fg_color=BG)

        # ── State ──────────────────────────────────────────────────────────
        self.video_info    = None
        self.downloading   = False
        self.dl_path       = str(Path.home() / "Downloads")
        self._cancelled    = False
        self._last_dl_size = 0
        self._accent       = YT_RED
        self._accent_dim   = YT_RED_DIM
        self._spin_active  = False
        self._spin_label   = None
        self._spin_idx     = 0

        # ── Queue ──────────────────────────────────────────────────────────
        self.queue         = []
        self.queue_running = False

        # ── History (list of dicts) ────────────────────────────────────────
        self.history = []

        self._load_settings()
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Persistence ───────────────────────────────────────────────────────────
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
                json.dumps({"dl_path": self.dl_path,
                            "history": self.history[-1000:]},
                           ensure_ascii=False, indent=2),
                "utf-8")
        except Exception:
            pass

    def _on_close(self):
        self._save_settings()
        self.destroy()

    # ══════════════════════════════════════════════════════════════════════════
    #  ROOT UI
    # ══════════════════════════════════════════════════════════════════════════
    def _build_ui(self):
        # Header — над вкладками
        hdr = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0)
        hdr.pack(fill="x")
        row = ctk.CTkFrame(hdr, fg_color="transparent")
        row.pack(padx=30, pady=16)
        ctk.CTkLabel(row, text="▶", font=(FONT, 26, "bold"),
                     text_color=YT_RED).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(row, text="♪", font=(FONT, 22, "bold"),
                     text_color=TT_PINK).pack(side="left", padx=(0, 12))
        ctk.CTkLabel(row, text="Video Downloader",
                     font=(FONT, 22, "bold"), text_color=FG).pack(side="left")
        ctk.CTkLabel(row, text="  YouTube · TikTok · Instagram · Rutube · и др.  v1.2",
                     font=(FONT, 11), text_color=FG3).pack(side="left", pady=(7, 0))

        # Tabs
        self.tabs = ctk.CTkTabview(
            self, fg_color=BG,
            segmented_button_fg_color=CARD,
            segmented_button_selected_color=YT_RED,
            segmented_button_selected_hover_color=YT_RED_DIM,
            segmented_button_unselected_color=CARD,
            segmented_button_unselected_hover_color=CARD2,
            text_color=FG, text_color_disabled=FG3,
            border_width=0)
        self.tabs.pack(fill="both", expand=True)

        self.tabs.add("📥  Загрузка")
        self.tabs.add("📊  Статистика")

        self._build_download_tab(self.tabs.tab("📥  Загрузка"))
        self._build_stats_tab(self.tabs.tab("📊  Статистика"))

    # ══════════════════════════════════════════════════════════════════════════
    #  TAB 1 — ЗАГРУЗКА
    # ══════════════════════════════════════════════════════════════════════════
    def _build_download_tab(self, tab):
        self.scroll = ctk.CTkScrollableFrame(
            tab, fg_color=BG,
            scrollbar_button_color=CARD2,
            scrollbar_button_hover_color="#333")
        self.scroll.pack(fill="both", expand=True)

        self._build_url_section()
        self._build_info_section()    # скрыт до загрузки
        self._build_format_section()  # скрыт до загрузки
        self._build_path_section()    # ← якорь для pack(before=)
        self._build_progress_section()
        self._build_action_buttons()  # ← якорь для progress
        self._build_queue_section()

    # ── URL ───────────────────────────────────────────────────────────────────
    def _build_url_section(self):
        self._lbl("ССЫЛКА  —  YouTube, TikTok, Instagram, Rutube и др.")
        card = self._card()
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=14)

        self.url_entry = ctk.CTkEntry(
            row,
            placeholder_text="https://youtube.com/...   или   https://tiktok.com/...",
            font=(FONT, 13), fg_color=CARD2, border_color=CARD2,
            text_color=FG, placeholder_text_color=FG3,
            height=46, corner_radius=10)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.url_entry.bind("<Return>", lambda _: self._fetch_info())
        self.url_entry.bind("<Control-v>", self._on_ctrl_v)

        ctk.CTkButton(
            row, text="Вставить", width=90, height=46,
            fg_color=CARD2, hover_color="#2e2e2e", text_color=FG2,
            font=(FONT, 12), corner_radius=10,
            command=self._paste_url).pack(side="left", padx=(0, 8))

        self.fetch_btn = ctk.CTkButton(
            row, text="Найти  ▶", width=110, height=46,
            fg_color=YT_RED, hover_color=YT_RED_DIM, text_color=FG,
            font=(FONT, 12, "bold"), corner_radius=10,
            command=self._fetch_info)
        self.fetch_btn.pack(side="left")

        self.fetch_status = ctk.CTkLabel(
            card, text="", font=(FONT, 11), text_color=FG3)
        self.fetch_status.pack(anchor="w", padx=16, pady=(0, 6))

    # ── Info card (скрыт) ─────────────────────────────────────────────────────
    def _build_info_section(self):
        self.info_card = ctk.CTkFrame(self.scroll, fg_color=CARD, corner_radius=14)
        row = ctk.CTkFrame(self.info_card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=14)

        self.thumb_lbl = ctk.CTkLabel(
            row, text="", width=160, height=90,
            fg_color=CARD2, corner_radius=8)
        self.thumb_lbl.pack(side="left", padx=(0, 16))

        col = ctk.CTkFrame(row, fg_color="transparent")
        col.pack(side="left", fill="both", expand=True)

        self.v_title    = ctk.CTkLabel(col, text="", font=(FONT, 14, "bold"),
                                        text_color=FG, wraplength=390,
                                        justify="left", anchor="w")
        self.v_title.pack(anchor="w")
        self.v_channel  = ctk.CTkLabel(col, text="", font=(FONT, 11),
                                        text_color=FG2, anchor="w")
        self.v_channel.pack(anchor="w", pady=(5, 0))
        self.v_duration = ctk.CTkLabel(col, text="", font=(FONT, 11),
                                        text_color=FG2, anchor="w")
        self.v_duration.pack(anchor="w", pady=(2, 0))
        self.v_views    = ctk.CTkLabel(col, text="", font=(FONT, 11),
                                        text_color=FG3, anchor="w")
        self.v_views.pack(anchor="w", pady=(2, 0))

    # ── Format (скрыт) ────────────────────────────────────────────────────────
    def _build_format_section(self):
        self.fmt_frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
        self._lbl("ФОРМАТ И КАЧЕСТВО", parent=self.fmt_frame)
        card = self._card(parent=self.fmt_frame)
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=14)

        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True, padx=(0, 12))
        ctk.CTkLabel(left, text="Тип файла", font=(FONT, 11),
                     text_color=FG2).pack(anchor="w", pady=(0, 5))
        self.type_var  = ctk.StringVar(value="Видео (MP4)")
        self.type_menu = ctk.CTkOptionMenu(
            left, variable=self.type_var,
            values=["Видео (MP4)", "Аудио (MP3)", "Аудио (M4A)"],
            fg_color=CARD2, button_color=YT_RED, button_hover_color=YT_RED_DIM,
            text_color=FG, font=(FONT, 12), dropdown_fg_color=CARD2,
            dropdown_text_color=FG, corner_radius=10, height=42,
            command=self._on_type_change)
        self.type_menu.pack(fill="x")

        right = ctk.CTkFrame(row, fg_color="transparent")
        right.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(right, text="Качество", font=(FONT, 11),
                     text_color=FG2).pack(anchor="w", pady=(0, 5))
        self.qual_var  = ctk.StringVar(value="Лучшее")
        self.qual_menu = ctk.CTkOptionMenu(
            right, variable=self.qual_var,
            values=["Лучшее", "1080p", "720p", "480p", "360p", "240p"],
            fg_color=CARD2, button_color=YT_RED, button_hover_color=YT_RED_DIM,
            text_color=FG, font=(FONT, 12), dropdown_fg_color=CARD2,
            dropdown_text_color=FG, corner_radius=10, height=42)
        self.qual_menu.pack(fill="x")

    # ── Path ──────────────────────────────────────────────────────────────────
    def _build_path_section(self):
        self._lbl("ПАПКА СОХРАНЕНИЯ")
        self.path_card = self._card()
        row = ctk.CTkFrame(self.path_card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=14)
        self.path_lbl = ctk.CTkLabel(
            row, text=self._trim(self.dl_path),
            font=(FONT, 12), text_color=FG2, anchor="w")
        self.path_lbl.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkButton(
            row, text="Выбрать", width=100, height=38,
            fg_color=CARD2, hover_color="#2e2e2e", text_color=FG2,
            font=(FONT, 12), corner_radius=10,
            command=self._browse_path).pack(side="right")

    # ── Progress (скрыт) ──────────────────────────────────────────────────────
    def _build_progress_section(self):
        self.prog_card = ctk.CTkFrame(self.scroll, fg_color=CARD, corner_radius=14)
        inner = ctk.CTkFrame(self.prog_card, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=14)

        sr = ctk.CTkFrame(inner, fg_color="transparent")
        sr.pack(fill="x", pady=(0, 8))
        self.status_lbl = ctk.CTkLabel(sr, text="", font=(FONT, 12, "bold"),
                                        text_color=FG)
        self.status_lbl.pack(side="left")
        self.pct_lbl = ctk.CTkLabel(sr, text="", font=(FONT, 12, "bold"),
                                     text_color=YT_RED)
        self.pct_lbl.pack(side="right")

        self.prog_bar = ctk.CTkProgressBar(
            inner, height=8, corner_radius=4,
            fg_color=CARD2, progress_color=YT_RED)
        self.prog_bar.pack(fill="x", pady=(0, 8))
        self.prog_bar.set(0)

        stats = ctk.CTkFrame(inner, fg_color="transparent")
        stats.pack(fill="x")
        self.speed_lbl = ctk.CTkLabel(stats, text="", font=(FONT, 11), text_color=FG3)
        self.speed_lbl.pack(side="left")
        self.size_lbl  = ctk.CTkLabel(stats, text="", font=(FONT, 11), text_color=FG3)
        self.size_lbl.pack(side="right", padx=(0, 20))
        self.eta_lbl   = ctk.CTkLabel(stats, text="", font=(FONT, 11), text_color=FG3)
        self.eta_lbl.pack(side="right")

    # ── Action buttons ────────────────────────────────────────────────────────
    def _build_action_buttons(self):
        self.btn_row = ctk.CTkFrame(self.scroll, fg_color="transparent")
        self.btn_row.pack(fill="x", padx=20, pady=(0, 12))

        self.dl_btn = ctk.CTkButton(
            self.btn_row, text="Скачать сейчас", height=52,
            fg_color=YT_RED, hover_color=YT_RED_DIM, text_color=FG,
            font=(FONT, 14, "bold"), corner_radius=14,
            command=self._toggle_download)
        self.dl_btn.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.q_add_btn = ctk.CTkButton(
            self.btn_row, text="+ В очередь", height=52, width=148,
            fg_color=CARD2, hover_color="#2e2e2e", text_color=FG2,
            font=(FONT, 13, "bold"), corner_radius=14,
            command=self._add_to_queue)
        self.q_add_btn.pack(side="left")

    # ── Queue section ─────────────────────────────────────────────────────────
    def _build_queue_section(self):
        self._lbl("ОЧЕРЕДЬ ЗАГРУЗКИ")
        self.queue_card = self._card()

        qhdr = ctk.CTkFrame(self.queue_card, fg_color="transparent")
        qhdr.pack(fill="x", padx=16, pady=(10, 4))

        self.q_count_lbl = ctk.CTkLabel(
            qhdr, text="Очередь пуста",
            font=(FONT, 12), text_color=FG3)
        self.q_count_lbl.pack(side="left")

        self.q_start_btn = ctk.CTkButton(
            qhdr, text="▶  Запустить всё", width=140, height=30,
            fg_color=GREEN, hover_color="#00993D", text_color=FG,
            font=(FONT, 11, "bold"), corner_radius=8,
            command=self._start_queue)
        self.q_start_btn.pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            qhdr, text="Очистить", width=90, height=30,
            fg_color=CARD2, hover_color="#2e2e2e", text_color=FG3,
            font=(FONT, 11), corner_radius=8,
            command=self._clear_queue).pack(side="right")

        self.queue_list = ctk.CTkFrame(self.queue_card, fg_color="transparent")
        self.queue_list.pack(fill="x", padx=12, pady=(0, 12))

        self._refresh_queue_ui()

    # ══════════════════════════════════════════════════════════════════════════
    #  TAB 2 — СТАТИСТИКА
    # ══════════════════════════════════════════════════════════════════════════
    def _build_stats_tab(self, tab):
        self.stats_scroll = ctk.CTkScrollableFrame(
            tab, fg_color=BG,
            scrollbar_button_color=CARD2,
            scrollbar_button_hover_color="#333")
        self.stats_scroll.pack(fill="both", expand=True)
        self._refresh_stats()

    def _refresh_stats(self):
        for w in self.stats_scroll.winfo_children():
            w.destroy()

        h = self.history
        today = date.today()
        month_key  = today.strftime("%Y-%m")
        week_ago   = (today - timedelta(days=7)).isoformat()

        total_count  = len(h)
        month_count  = sum(1 for r in h if r.get("date", "").startswith(month_key))
        week_count   = sum(1 for r in h if r.get("date", "") >= week_ago)
        total_size   = sum(r.get("size_bytes", 0) for r in h)

        # ── Summary cards ─────────────────────────────────────────────────────
        self._lbl("ОБЩАЯ СТАТИСТИКА", parent=self.stats_scroll)
        cards = ctk.CTkFrame(self.stats_scroll, fg_color="transparent")
        cards.pack(fill="x", padx=20, pady=(0, 20))

        self._summary_card(cards, "Всего загрузок",  str(total_count),  YT_RED)
        self._summary_card(cards, "За этот месяц",   str(month_count),  BLUE)
        self._summary_card(cards, "За 7 дней",        str(week_count),   GREEN)
        self._summary_card(cards, "Объём данных",     fmt_size(total_size), ORANGE)

        if not h:
            ctk.CTkLabel(
                self.stats_scroll,
                text="Пока нет загрузок.\nСкачай первое видео — здесь появится статистика!",
                font=(FONT, 13), text_color=FG3, justify="center"
            ).pack(pady=50)
            return

        # ── По платформам ─────────────────────────────────────────────────────
        plat_counts = defaultdict(int)
        for r in h:
            plat_counts[r.get("platform", "other")] += 1
        sorted_plat = sorted(plat_counts.items(), key=lambda x: -x[1])

        self._lbl("ПО ПЛАТФОРМАМ", parent=self.stats_scroll)
        plat_card = ctk.CTkFrame(self.stats_scroll, fg_color=CARD, corner_radius=14)
        plat_card.pack(fill="x", padx=20, pady=(0, 20))
        plat_inner = ctk.CTkFrame(plat_card, fg_color="transparent")
        plat_inner.pack(fill="x", padx=24, pady=18)

        max_p = sorted_plat[0][1] if sorted_plat else 1
        for key, cnt in sorted_plat:
            color, name = PLATFORMS.get(key, ("#888", key.title()))
            self._stat_bar(plat_inner, name, cnt, max_p, color)

        # ── Топ каналов ───────────────────────────────────────────────────────
        ch_counts = defaultdict(int)
        for r in h:
            ch = (r.get("channel") or "").strip()
            if ch:
                ch_counts[ch] += 1
        top_ch = sorted(ch_counts.items(), key=lambda x: -x[1])[:10]

        if top_ch:
            self._lbl("ТОП КАНАЛОВ / АВТОРОВ", parent=self.stats_scroll)
            ch_card = ctk.CTkFrame(self.stats_scroll, fg_color=CARD, corner_radius=14)
            ch_card.pack(fill="x", padx=20, pady=(0, 20))
            ch_inner = ctk.CTkFrame(ch_card, fg_color="transparent")
            ch_inner.pack(fill="x", padx=24, pady=18)
            max_c = top_ch[0][1]
            for ch, cnt in top_ch:
                self._stat_bar(ch_inner, ch, cnt, max_c, PURPLE)

        # ── По месяцам (последние 8) ───────────────────────────────────────────
        monthly = defaultdict(int)
        for r in h:
            d = r.get("date", "")
            if d:
                monthly[d[:7]] += 1
        months = sorted(monthly.items())[-8:]

        if months:
            self._lbl("ПО МЕСЯЦАМ", parent=self.stats_scroll)
            mo_card = ctk.CTkFrame(self.stats_scroll, fg_color=CARD, corner_radius=14)
            mo_card.pack(fill="x", padx=20, pady=(0, 20))
            mo_inner = ctk.CTkFrame(mo_card, fg_color="transparent")
            mo_inner.pack(fill="x", padx=24, pady=18)
            max_m = max(v for _, v in months)
            for ym, cnt in months:
                try:
                    y, m = ym.split("-")
                    label = f"{int(m):02d}.{y}"
                except Exception:
                    label = ym
                self._stat_bar(mo_inner, label, cnt, max_m, BLUE)

        # ── Форматы ───────────────────────────────────────────────────────────
        fmt_counts = defaultdict(int)
        for r in h:
            fmt_counts[r.get("format", "?").upper()] += 1
        if fmt_counts:
            self._lbl("ПО ФОРМАТАМ", parent=self.stats_scroll)
            fmt_card = ctk.CTkFrame(self.stats_scroll, fg_color=CARD, corner_radius=14)
            fmt_card.pack(fill="x", padx=20, pady=(0, 24))
            fmt_inner = ctk.CTkFrame(fmt_card, fg_color="transparent")
            fmt_inner.pack(fill="x", padx=24, pady=18)
            fmt_colors = {"MP4": YT_RED, "MP3": GREEN, "M4A": ORANGE}
            max_f = max(fmt_counts.values())
            for fmt, cnt in sorted(fmt_counts.items(), key=lambda x: -x[1]):
                self._stat_bar(fmt_inner, fmt, cnt, max_f,
                               fmt_colors.get(fmt, BLUE))

    def _summary_card(self, parent, title, value, color):
        card = ctk.CTkFrame(parent, fg_color=CARD, corner_radius=14)
        card.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkLabel(card, text=value, font=(FONT, 28, "bold"),
                     text_color=color).pack(pady=(18, 2))
        ctk.CTkLabel(card, text=title, font=(FONT, 11),
                     text_color=FG3).pack(pady=(0, 14))

    def _stat_bar(self, parent, label, count, max_count, color):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=5)

        # Truncate long channel names
        disp = (label[:30] + "…") if len(label) > 31 else label
        ctk.CTkLabel(row, text=disp, font=(FONT, 12), text_color=FG2,
                     width=170, anchor="w").pack(side="left")

        bar = ctk.CTkProgressBar(row, height=16, corner_radius=6,
                                  fg_color=CARD2, progress_color=color)
        bar.set((count / max_count) if max_count > 0 else 0)
        bar.pack(side="left", fill="x", expand=True, padx=(10, 10))

        ctk.CTkLabel(row, text=str(count), font=(FONT, 12, "bold"),
                     text_color=FG, width=36, anchor="e").pack(side="right")

    # ══════════════════════════════════════════════════════════════════════════
    #  QUEUE LOGIC
    # ══════════════════════════════════════════════════════════════════════════
    def _add_to_queue(self):
        if not self.video_info:
            messagebox.showwarning("Внимание", "Сначала найдите видео по ссылке.")
            return

        item = {
            "url":      self.video_info.get("webpage_url") or self.url_entry.get().strip(),
            "info":     self.video_info,
            "type":     self.type_var.get(),
            "quality":  self.qual_var.get(),
            "platform": detect_platform(self.video_info),
            "title":    self.video_info.get("title", "Неизвестное видео"),
            "channel":  self.video_info.get("uploader") or self.video_info.get("channel", ""),
            "duration": self.video_info.get("duration", 0),
            "status":   "pending",
            "size_bytes": 0,
            "status_lbl": None,
        }
        self.queue.append(item)
        self._refresh_queue_ui()

        # Сбрасываем поля для следующего видео
        self.url_entry.delete(0, "end")
        self.video_info = None
        self.info_card.pack_forget()
        self.fmt_frame.pack_forget()
        self.fetch_status.configure(text="✓  Добавлено в очередь", text_color=GREEN)
        self.after(2000, lambda: self.fetch_status.configure(text=""))

    def _remove_from_queue(self, item):
        if item.get("status") == "downloading":
            return
        if item in self.queue:
            self.queue.remove(item)
        self._refresh_queue_ui()

    def _clear_queue(self):
        self.queue = [i for i in self.queue if i["status"] == "downloading"]
        self._refresh_queue_ui()

    def _refresh_queue_ui(self):
        for w in self.queue_list.winfo_children():
            w.destroy()

        total = len(self.queue)
        done  = sum(1 for i in self.queue if i["status"] == "done")

        if total == 0:
            self.q_count_lbl.configure(text="Очередь пуста")
            ctk.CTkLabel(self.queue_list,
                         text="Найди видео и нажми «+ В очередь»",
                         font=(FONT, 12), text_color=FG3).pack(pady=12)
        else:
            self.q_count_lbl.configure(text=f"{done}/{total} загружено")
            for item in self.queue:
                self._render_queue_item(item)

    def _render_queue_item(self, item):
        plat_color, _ = PLATFORMS.get(item["platform"], ("#888", ""))
        STATUS = {
            "pending":     (FG3,       "Ожидает"),
            "downloading": (ORANGE,    "Загрузка..."),
            "done":        (GREEN,     "Готово ✓"),
            "error":       ("#FF4444", "Ошибка ✗"),
        }
        sc, st = STATUS.get(item["status"], (FG3, ""))
        bg = "#141f14" if item["status"] == "done" else CARD

        row = ctk.CTkFrame(self.queue_list, fg_color=bg, corner_radius=8)
        row.pack(fill="x", pady=2)
        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(inner, text="●", font=(FONT, 14, "bold"),
                     text_color=plat_color, width=18).pack(side="left", padx=(0, 8))

        title = item["title"]
        title = (title[:52] + "…") if len(title) > 53 else title
        ctk.CTkLabel(inner, text=title, font=(FONT, 12),
                     text_color=FG, anchor="w").pack(side="left", fill="x", expand=True)

        slbl = ctk.CTkLabel(inner, text=st, font=(FONT, 11),
                             text_color=sc, width=95, anchor="e")
        slbl.pack(side="right", padx=(8, 0))
        item["status_lbl"] = slbl

        if item["status"] in ("pending", "error"):
            ctk.CTkButton(
                inner, text="✕", width=28, height=28,
                fg_color="transparent", hover_color=CARD2,
                text_color=FG3, font=(FONT, 11), corner_radius=6,
                command=lambda i=item: self._remove_from_queue(i)
            ).pack(side="right")

    def _start_queue(self):
        if self.queue_running:
            return
        if not any(i["status"] == "pending" for i in self.queue):
            messagebox.showinfo("Очередь", "Нет видео для загрузки.\nДобавь видео через «+ В очередь».")
            return
        self.queue_running = True
        self.q_start_btn.configure(text="⏳  Идёт загрузка...", state="disabled",
                                    fg_color="#555")
        threading.Thread(target=self._run_queue, daemon=True).start()

    def _run_queue(self):
        while True:
            pending = [i for i in self.queue if i["status"] == "pending"]
            if not pending:
                break
            item = pending[0]
            item["status"] = "downloading"
            self.after(0, self._refresh_queue_ui)
            self.after(0, self._show_queue_progress, item)

            ok = self._download_item_sync(item)
            item["status"] = "done" if ok else "error"
            self.after(0, self._refresh_queue_ui)
            self.after(0, self._record_history, item)

        self.queue_running = False
        self.after(0, lambda: self.q_start_btn.configure(
            text="▶  Запустить всё", state="normal", fg_color=GREEN))
        self.after(0, self._refresh_stats)

    def _show_queue_progress(self, item):
        if not self.prog_card.winfo_ismapped():
            self.prog_card.pack(fill="x", padx=20, pady=(0, 20),
                                before=self.btn_row)
        self.prog_bar.set(0)
        title = (item["title"][:46] + "…") if len(item["title"]) > 47 else item["title"]
        self.status_lbl.configure(text=f"Очередь: {title}", text_color=FG)
        self.pct_lbl.configure(text="0%", text_color=ORANGE)
        self.speed_lbl.configure(text="")
        self.eta_lbl.configure(text="")
        self.size_lbl.configure(text="")

    def _download_item_sync(self, item):
        """Синхронная загрузка одного элемента очереди из потока. Возвращает True/False."""
        fmt_str, ext, post = self._get_ydl_format(item["type"], item["quality"])
        self._last_dl_size = 0
        opts = {
            "format":      fmt_str,
            "outtmpl":     os.path.join(self.dl_path, "%(title)s.%(ext)s"),
            "noplaylist":  True,
            "progress_hooks": [self._progress_hook],
            "postprocessors": post,
            "quiet": True, "no_warnings": True,
        }
        if ext == "mp4":
            opts["merge_output_format"] = "mp4"
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([item["url"]])
            item["size_bytes"] = self._last_dl_size
            self.after(0, lambda: [
                self.prog_bar.set(1.0),
                self.pct_lbl.configure(text="100%", text_color=GREEN),
                self.status_lbl.configure(text="✓  Готово!", text_color=GREEN),
            ])
            return True
        except Exception as e:
            self.after(0, lambda: self.status_lbl.configure(
                text="✗  Ошибка в очереди", text_color="#FF4444"))
            return False

    def _record_history(self, item):
        fmt_raw = item.get("type", "")
        fmt_label = fmt_raw.split("(")[-1].replace(")", "").strip()
        self.history.append({
            "title":      item["title"],
            "channel":    item.get("channel", ""),
            "platform":   item.get("platform", "other"),
            "format":     fmt_label or "MP4",
            "size_bytes": item.get("size_bytes", 0),
            "date":       date.today().isoformat(),
            "duration":   item.get("duration", 0),
            "url":        item["url"],
        })
        self._save_settings()

    # ══════════════════════════════════════════════════════════════════════════
    #  IMMEDIATE DOWNLOAD
    # ══════════════════════════════════════════════════════════════════════════
    def _toggle_download(self):
        if self.downloading:
            self._cancel()
        else:
            self._start_download()

    def _start_download(self):
        if not self.video_info:
            messagebox.showwarning("Внимание", "Сначала найдите видео по ссылке.")
            return
        self.downloading   = True
        self._cancelled    = False
        self._last_dl_size = 0
        self.dl_btn.configure(text="◼  Остановить",
                              fg_color="#3a3a3a", hover_color="#444")
        if not self.prog_card.winfo_ismapped():
            self.prog_card.pack(fill="x", padx=20, pady=(0, 20),
                                before=self.btn_row)
        self.prog_bar.set(0)
        self.pct_lbl.configure(text="0%", text_color=self._accent)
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
        self.dl_btn.configure(text="Скачать сейчас",
                              fg_color=self._accent, hover_color=self._accent_dim)
        self.status_lbl.configure(text="Отменено", text_color=ORANGE)
        self.after(2000, lambda: self.status_lbl.configure(text="", text_color=FG))

    def _download_thread(self):
        fmt_str, ext, post = self._get_ydl_format(
            self.type_var.get(), self.qual_var.get())
        url = self.video_info.get("webpage_url") or self.url_entry.get().strip()
        opts = {
            "format":      fmt_str,
            "outtmpl":     os.path.join(self.dl_path, "%(title)s.%(ext)s"),
            "noplaylist":  True,
            "progress_hooks": [self._progress_hook],
            "postprocessors": post,
            "quiet": True, "no_warnings": True,
        }
        if ext == "mp4":
            opts["merge_output_format"] = "mp4"
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            if not self._cancelled:
                rec = {
                    "title":      self.video_info.get("title", ""),
                    "channel":    (self.video_info.get("uploader")
                                   or self.video_info.get("channel", "")),
                    "platform":   detect_platform(self.video_info),
                    "format":     ext.upper(),
                    "size_bytes": self._last_dl_size,
                    "date":       date.today().isoformat(),
                    "duration":   self.video_info.get("duration", 0),
                    "url":        url,
                }
                self.history.append(rec)
                self._save_settings()
                self.after(0, self._on_done, ext)
        except Exception as e:
            if not self._cancelled:
                self.after(0, self._on_error, str(e))

    def _get_ydl_format(self, type_val, qual_val):
        if "MP3" in type_val:
            return ("bestaudio/best", "mp3",
                    [{"key": "FFmpegExtractAudio",
                      "preferredcodec": "mp3", "preferredquality": "192"}])
        if "M4A" in type_val:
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
        return (qmap.get(qual_val, "bestvideo+bestaudio/best"), "mp4", [])

    def _progress_hook(self, d):
        if self._cancelled:
            raise Exception("Отменено пользователем")
        if d["status"] == "downloading":
            dl  = d.get("downloaded_bytes", 0)
            tot = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            pct = (dl / tot * 100) if tot else 0
            self._last_dl_size = dl
            self.after(0, self._upd_progress,
                       pct, d.get("speed"), d.get("eta"), dl, tot)
        elif d["status"] == "finished":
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
        self.dl_btn.configure(text="Скачать сейчас",
                              fg_color=self._accent, hover_color=self._accent_dim)
        self._refresh_stats()
        self.after(3500, lambda: [
            self.status_lbl.configure(text="", text_color=FG),
            self.pct_lbl.configure(text_color=self._accent),
        ])

    def _on_error(self, msg):
        self.downloading = False
        self._stop_spinner()
        self.status_lbl.configure(text="✗  Ошибка", text_color="#FF4444")
        self.dl_btn.configure(text="Скачать сейчас",
                              fg_color=self._accent, hover_color=self._accent_dim)
        messagebox.showerror("Ошибка загрузки", msg[:400])
        self.after(3000, lambda: self.status_lbl.configure(text="", text_color=FG))

    # ══════════════════════════════════════════════════════════════════════════
    #  FETCH INFO
    # ══════════════════════════════════════════════════════════════════════════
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
            with yt_dlp.YoutubeDL(
                    {"quiet": True, "no_warnings": True,
                     "skip_download": True}) as ydl:
                info = ydl.extract_info(url, download=False)
            self.video_info = info
            self.after(0, self._on_info_loaded, info)
        except Exception as e:
            self.after(0, self._on_info_error, str(e))

    def _on_info_loaded(self, info):
        self._stop_spinner()
        self.fetch_btn.configure(state="normal", text="Найти  ▶")
        self.fetch_status.configure(text="✓  Видео найдено", text_color=GREEN)

        platform = detect_platform(info)
        if platform == "tiktok":
            self._accent, self._accent_dim, ch_icon = TT_PINK, TT_PINK_DIM, "♪"
        else:
            self._accent, self._accent_dim, ch_icon = YT_RED, YT_RED_DIM, "📺"

        for w in (self.dl_btn, self.fetch_btn):
            w.configure(fg_color=self._accent, hover_color=self._accent_dim)
        self.pct_lbl.configure(text_color=self._accent)
        self.prog_bar.configure(progress_color=self._accent)

        if not self.info_card.winfo_ismapped():
            self.info_card.pack(fill="x", padx=20, pady=(0, 20),
                                before=self.path_card)
        if not self.fmt_frame.winfo_ismapped():
            self.fmt_frame.pack(fill="x", padx=0, pady=0,
                                before=self.path_card)

        title = info.get("title", "Неизвестно")
        self.v_title.configure(
            text=title if len(title) <= 70 else title[:67] + "…")
        channel = (info.get("uploader") or info.get("channel")
                   or info.get("creator", ""))
        self.v_channel.configure(text=f"{ch_icon}  {channel}")
        self.v_duration.configure(text=f"⏱  {fmt_dur(info.get('duration'))}")
        views = info.get("view_count")
        self.v_views.configure(
            text=f"👁  {views:,} просмотров" if views else "")
        thumb = info.get("thumbnail")
        if thumb:
            threading.Thread(target=self._load_thumb,
                             args=(thumb,), daemon=True).start()

    def _on_info_error(self, msg):
        self._stop_spinner()
        self.fetch_btn.configure(state="normal", text="Найти  ▶")
        self.fetch_status.configure(text="✗  Не удалось загрузить",
                                    text_color="#FF4444")
        messagebox.showerror(
            "Ошибка",
            f"Не удалось получить информацию о видео.\n\n{msg[:300]}")

    def _load_thumb(self, url):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as r:
                data = r.read()
            img = Image.open(io.BytesIO(data)).resize((160, 90), Image.LANCZOS)
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img,
                                   size=(160, 90))
            self.after(0, lambda: self.thumb_lbl.configure(
                image=ctk_img, text=""))
            self.thumb_lbl._ctk_image = ctk_img
        except Exception:
            pass

    # ══════════════════════════════════════════════════════════════════════════
    #  HELPERS
    # ══════════════════════════════════════════════════════════════════════════
    def _on_ctrl_v(self, event):
        try:
            clip = self.clipboard_get().strip()
            self.url_entry.delete(0, "end")
            self.url_entry.insert(0, clip)
            self.after(50, self._fetch_info)
        except Exception:
            pass
        return "break"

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
            self.path_lbl.configure(text=self._trim(p))
            self._save_settings()

    def _on_type_change(self, val):
        if "Аудио" in val:
            self.qual_menu.configure(state="disabled")
            self.qual_var.set("Лучшее")
        else:
            self.qual_menu.configure(state="normal")

    def _lbl(self, text, parent=None):
        p = parent or self.scroll
        ctk.CTkLabel(p, text=text, font=(FONT, 10, "bold"),
                     text_color=FG3).pack(anchor="w", padx=30, pady=(0, 6))

    def _card(self, parent=None):
        p = parent or self.scroll
        f = ctk.CTkFrame(p, fg_color=CARD, corner_radius=14)
        f.pack(fill="x", padx=20, pady=(0, 20))
        return f

    @staticmethod
    def _trim(p, n=58):
        return ("…" + p[-(n - 1):]) if len(p) > n else p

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
