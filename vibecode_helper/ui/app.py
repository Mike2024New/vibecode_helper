import json
import uuid
from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk
from loguru import logger

from ..config import (
    DEFAULT_GLOBAL_EXCLUDES,
    DEFAULT_PRESETS,
    get_app_executable_path,
    get_resource_path,
    is_frozen_exe,
)
from ..logger_setup import ensure_gitignore, setup_logger
from .tab_context import ContextTabMixin
from .tab_main import MainTabMixin
from .tab_settings import SettingsTabMixin

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class CodePasterApp(ctk.CTk, MainTabMixin, ContextTabMixin, SettingsTabMixin):
    def __init__(self):
        super().__init__()

        self.app_path = get_app_executable_path()
        self.app_dir = self.app_path.parent
        self.presets_file = self.app_dir / "presets.json"

        if is_frozen_exe():
            default_root = self.app_dir.parent
            self.gitignore_entry = f"{self.app_dir.name}/"
        else:
            default_root = self.app_dir
            self.gitignore_entry = ""

        self.project_root = str(default_root)
        self.is_pinned = False
        self.session_id = uuid.uuid4().hex[:8]

        self.font_family = "Consolas"
        self.font_size = 15
        self.appearance_mode = "dark"
        self._hint_after_id = None

        self.presets: list[dict] = []
        self.global_excludes: list[str] = []
        self.load_presets_config()

        setup_logger(self.app_dir, self.session_id)

        self.title(f"VibeCode Helper [{self.session_id}]")
        self.geometry("760x435")
        self.minsize(680, 385)
        self.apply_window_icon()

        self.setup_ui()
        self.bind_universal_hotkeys()

        mode_str = "EXE (боевой режим)" if is_frozen_exe() else "DEV (.py)"
        logger.info(f"Запуск утилиты [{mode_str}]. Корень: {self.project_root}")
        self.log(f"[СТАРТ] Сессия: {self.session_id} | Режим: {mode_str}")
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

    def load_presets_config(self):
        if self.presets_file.exists():
            try:
                data = json.loads(self.presets_file.read_text(encoding="utf-8"))
                self.presets = data.get("presets", DEFAULT_PRESETS)
                self.global_excludes = data.get("global_excludes", DEFAULT_GLOBAL_EXCLUDES)
                self.appearance_mode = data.get("appearance_mode", "dark")
                ctk.set_appearance_mode(self.appearance_mode)
                return
            except Exception:
                pass
        self.presets = [dict(p) for p in DEFAULT_PRESETS]
        self.global_excludes = list(DEFAULT_GLOBAL_EXCLUDES)
        self.save_presets_config()

    def save_presets_config(self):
        data = {
            "presets": self.presets,
            "global_excludes": self.global_excludes,
            "appearance_mode": self.appearance_mode,
        }
        try:
            self.presets_file.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            logger.error(f"Не удалось сохранить presets.json: {e}")

    def apply_window_icon(self):
        icon_candidates = [
            get_resource_path("app.ico"),
            self.app_dir / "app.ico",
        ]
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

        self.tabview = ctk.CTkTabview(self, corner_radius=8)
        self.tabview.grid(row=0, column=0, padx=12, pady=(6, 12), sticky="nsew")

        self.tab_main = self.tabview.add("Главная")
        self.tab_context = self.tabview.add("📦 Контекст")
        self.tab_settings = self.tabview.add("⚙ Настройки")

        self.build_main_tab()
        self.build_context_tab()
        self.build_settings_tab()

    def bind_universal_hotkeys(self):
        def keypress(event):
            if event.state & 4:
                if event.keycode == 86:
                    event.widget.event_generate("<<Paste>>")
                    return "break"
                elif event.keycode == 67:
                    event.widget.event_generate("<<Copy>>")
                    return "break"
                elif event.keycode == 65:
                    event.widget.event_generate("<<SelectAll>>")
                    return "break"

        self.bind_all("<KeyPress>", keypress)

    def change_font_family(self, new_family: str):
        self.font_family = new_family
        self.apply_fonts()

    def change_font_size(self, value: float):
        self.font_size = int(round(value))
        self.font_size_label.configure(text=f"{self.font_size} px")
        self.apply_fonts()

    def apply_fonts(self):
        self.path_entry.configure(font=(self.font_family, self.font_size))
        self.log_box.configure(font=(self.font_family, max(11, self.font_size - 1)))

    def toggle_pin(self):
        self.is_pinned = not self.is_pinned
        self.attributes("-topmost", self.is_pinned)
        if self.is_pinned:
            self.pin_btn.configure(
                text="📌 Закреплено",
                fg_color="#2e7d32",
                hover_color="#1b5e20",
                text_color="white",
            )
            self.log("[INFO] Окно закреплено поверх всех окон.")
        else:
            self.pin_btn.configure(
                text="📌 Поверх",
                fg_color=("gray78", "#3a3a3a"),
                hover_color=("gray68", "#4a4a4a"),
                text_color=("gray10", "white"),
            )
            self.log("[INFO] Закрепление окна снято.")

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
