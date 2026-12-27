import re
import uuid
from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk
from loguru import logger

from ..config import (
    get_app_executable_path,
    get_app_version,
    get_resource_path,
    is_frozen_exe,
)
from ..history import HistoryManager
from ..logger_setup import ensure_gitignore, setup_logger
from .auto_watch import AutoWatchMixin
from .mini_bar import build_mini_mode_frame
from .tab_context import ContextTabMixin
from .tab_main import MainTabMixin
from .tab_prompts import PromptsTabMixin
from .tab_settings import SettingsTabMixin
from .tab_tokens import TokensTabMixin
from .window_state import WindowStateMixin

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class CodePasterApp(
    ctk.CTk,
    WindowStateMixin,
    AutoWatchMixin,
    MainTabMixin,
    ContextTabMixin,
    PromptsTabMixin,
    TokensTabMixin,
    SettingsTabMixin,
):
    def __init__(self):
        super().__init__()

        self.app_path = get_app_executable_path()
        self.app_dir = self.app_path.parent
        self.presets_file = self.app_dir / "presets.json"
        self.app_version = get_app_version()

        if is_frozen_exe():
            default_root = self.app_dir.parent
            self.gitignore_entry = f"{self.app_dir.name}/"
        else:
            default_root = self.app_dir
            self.gitignore_entry = ""

        self.project_root = str(default_root)
        self.is_pinned = False
        self.is_compact_mode = False
        self.is_auto_watch = False
        self._auto_watch_after_id = None
        self._last_clipboard_hash: str | None = None
        self._pulse_after_id = None
        self._full_geometry_backup: str | None = None
        self.session_id = uuid.uuid4().hex[:8]

        self.font_family = "Consolas"
        self.font_size = 15
        self.appearance_mode = "dark"
        self.history_limit = 10
        self.marker_search_lines = 20
        self.include_prompts_in_context = False
        self.window_geometry: str | None = None
        self._hint_after_id = None

        self.presets: list[dict] = []
        self.global_excludes: list[str] = []
        self.prompts: list[dict] = []
        self.load_presets_config()

        self.history = HistoryManager(max_items=self.history_limit)
        setup_logger(self.app_dir, self.session_id)

        self.title(f"VibeCode Helper v{self.app_version}")
        self.minsize(720, 400)
        self.apply_saved_geometry()
        self.apply_window_icon()

        self.setup_ui()
        self.bind_universal_hotkeys()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        mode_str = "EXE (боевой режим)" if is_frozen_exe() else "DEV (.py)"
        logger.info(
            f"Запуск утилиты v{self.app_version} [{mode_str}]. Корень: {self.project_root}"
        )
        self.log(f"[СТАРТ] v{self.app_version} | Сессия: {self.session_id} | {mode_str}")
        self.log(f"[КОРЕНЬ] {self.project_root}")

        self.sync_gitignore()

    def sync_gitignore(self):
        try:
            msg = ensure_gitignore(Path(self.project_root), self.gitignore_entry)
            if msg:
                self.log(msg)
        except Exception as e:
            self.log(f"[WARN] Не удалось обновить .gitignore: {e}")
            logger.warning(f"Ошибка при обновлении .gitignore: {e}")

    def apply_window_icon(self):
        icon_candidates = [get_resource_path("app.ico"), self.app_dir / "app.ico"]
        for icon_path in icon_candidates:
            if icon_path.exists():
                try:
                    self.iconbitmap(str(icon_path))
                    break
                except Exception:
                    pass

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.tabview = ctk.CTkTabview(self, corner_radius=8, command=self.on_tab_changed)
        self.tabview.grid(row=0, column=0, padx=12, pady=(6, 12), sticky="nsew")

        self.tab_main = self.tabview.add("Главная")
        self.tab_context = self.tabview.add("📦 Контекст")
        self.tab_prompts = self.tabview.add("💬 Промпты")
        self.tab_tokens = self.tabview.add("📊 Токены")
        self.tab_settings = self.tabview.add("⚙ Настройки")

        self.build_main_tab()
        self.build_context_tab()
        self.build_prompts_tab()
        self.build_tokens_tab()
        self.build_settings_tab()

        self.mini_frame = build_mini_mode_frame(self)

    def toggle_compact_mode(self):
        """Переключает окно между полным видом и компактной плашкой «Вставить»."""
        if not self.is_compact_mode:
            self._full_geometry_backup = self.geometry()
            self.is_compact_mode = True
            self.tabview.grid_remove()
            self.mini_frame.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
            self.minsize(280, 102)

            match = re.match(r"^\d+x\d+\+(-?\d+)\+(-?\d+)$", self._full_geometry_backup or "")
            if match:
                x, y = match.groups()
                self.geometry(f"340x110+{x}+{y}")
            else:
                self.geometry("340x110")
            self.log("[INFO] Включён компактный мини-режим.")
        else:
            self.is_compact_mode = False
            self.mini_frame.grid_remove()
            self.tabview.grid(row=0, column=0, padx=12, pady=(6, 12), sticky="nsew")
            self.minsize(720, 400)

            if self._full_geometry_backup:
                self.geometry(self._full_geometry_backup)
            else:
                self.geometry("820x460")
            self.log("[INFO] Возврат в полный режим.")

    def on_tab_changed(self):
        current_tab = self.tabview.get()
        if current_tab != "📊 Токены":
            self.clear_token_analyzer()
        if current_tab == "📦 Контекст":
            self.refresh_all_presets_stats()

    def change_font_family(self, new_family: str):
        self.font_family = new_family
        self.apply_fonts()
        self.save_presets_config()

    def change_font_size(self, value: float):
        self.font_size = int(round(value))
        self.font_size_label.configure(text=f"{self.font_size} px")
        self.apply_fonts()
        self.save_presets_config()

    def apply_fonts(self):
        self.path_entry.configure(font=(self.font_family, self.font_size))
        small_font = (self.font_family, max(11, self.font_size - 2))
        self.log_box.configure(font=small_font)
        self.token_textbox.configure(font=small_font)

    def toggle_pin(self):
        self.is_pinned = not self.is_pinned
        self.attributes("-topmost", self.is_pinned)

        if self.is_pinned:
            btn_kwargs = {
                "fg_color": "#2e7d32",
                "hover_color": "#1b5e20",
                "text_color": "white",
            }
            self.log("[INFO] Окно закреплено поверх всех окон.")
        else:
            btn_kwargs = {
                "fg_color": ("gray78", "#3a3a3a"),
                "hover_color": ("gray68", "#4a4a4a"),
                "text_color": ("gray10", "white"),
            }
            self.log("[INFO] Закрепление окна снято.")

        self.pin_btn.configure(**btn_kwargs)
        if hasattr(self, "mini_pin_btn"):
            self.mini_pin_btn.configure(**btn_kwargs)

    def get_root_display_text(self) -> str:
        if len(self.project_root) > 45:
            return f"...{self.project_root[-42:]}"
        return self.project_root

    def select_project_root(self):
        if self.is_pinned:
            self.attributes("-topmost", False)

        folder = filedialog.askdirectory(
            title="Выберите временный корень проекта (только для этой сессии)",
            initialdir=self.project_root,
        )

        if self.is_pinned:
            self.attributes("-topmost", True)

        if folder:
            self.project_root = str(Path(folder).resolve())
            self.root_label.configure(text=f"Корень: {self.get_root_display_text()}")
            self.settings_root_label.configure(text=self.project_root)
            self.log(f"[СЕССИЯ] Временный корень изменён: {self.project_root}")
            logger.info(f"Пользователь временно сменил корень проекта на: {self.project_root}")
            self.sync_gitignore()

    def log(self, message: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

        if hasattr(self, "mini_status_label"):
            short_msg = message if len(message) <= 34 else message[:31] + "..."
            color = (
                ("#c62828", "#ef5350")
                if ("[ОШИБКА]" in message or "[ПРЕДУПРЕЖДЕНИЕ]" in message)
                else ("#2e7d32", "#81c784")
            )
            self.mini_status_label.configure(text=short_msg, text_color=color)
