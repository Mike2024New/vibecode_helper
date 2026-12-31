import uuid
from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk
from loguru import logger

from ..config import (
    DEFAULT_CORRUPT_MARKERS,
    DEFAULT_GLOBAL_EXCLUDES,
    DEFAULT_PRESETS,
    DEFAULT_TAG_PREFIX,
    build_default_prompts,
    get_app_executable_path,
    get_app_version,
    is_frozen_exe,
)
from ..history import HistoryManager
from ..logger_setup import ensure_gitignore, setup_logger
from ..stt_engine import LocalSTTEngine
from .auto_watch import AutoWatchMixin
from .color_themes import apply_app_color_theme
from .hotkey_bindings import (
    TAB_CONTEXT,
    TAB_HELP,
    TAB_MAIN,
    TAB_NOTEPAD,
    TAB_PROMPTS,
    TAB_SCRIPTS,
    TAB_SETTINGS,
    TAB_TOKENS,
)
from .mini_bar import build_mini_mode_frame
from .resource_monitor import AppResourceMonitor
from .tab_context import ContextTabMixin
from .tab_help import HelpTabMixin
from .tab_main import MainTabMixin
from .tab_notepad import NotepadTabMixin
from .tab_prompts import PromptsTabMixin
from .tab_scripts import ScriptsTabMixin
from .tab_settings import SettingsTabMixin
from .tab_tokens import TokensTabMixin
from .window_modes import WindowModesMixin
from .window_state import WindowStateMixin

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class CodePasterApp(
    ctk.CTk,
    WindowStateMixin,
    WindowModesMixin,
    AutoWatchMixin,
    MainTabMixin,
    ContextTabMixin,
    PromptsTabMixin,
    TokensTabMixin,
    NotepadTabMixin,
    ScriptsTabMixin,
    SettingsTabMixin,
    HelpTabMixin,
):
    def __init__(self):
        super().__init__()
        self._is_closing = False

        self.exe_path = get_app_executable_path()
        self.app_dir = self.exe_path.parent
        self.app_version = get_app_version()
        self.session_id = uuid.uuid4().hex[:8]
        setup_logger(self.app_dir, self.session_id)

        self.presets_file = self.app_dir / "presets.json"
        self.models_dir = self.app_dir / "models"
        self.stt_engine = LocalSTTEngine(self.models_dir)
        self._stt_engine = self.stt_engine

        if is_frozen_exe():
            self.project_root = str(self.app_dir.parent.resolve())
        else:
            self.project_root = str(self.app_dir.resolve())

        self.tag_prefix = DEFAULT_TAG_PREFIX
        self.presets = [dict(p) for p in DEFAULT_PRESETS]
        self.preset_groups = []
        self.scripts = []
        self.prompts = build_default_prompts(self.tag_prefix)
        self.global_excludes = list(DEFAULT_GLOBAL_EXCLUDES)
        self.corrupt_markers = list(DEFAULT_CORRUPT_MARKERS)
        self.appearance_mode = "dark"
        self.window_geometry = None
        self.history_limit = 10
        self.marker_search_lines = 20
        self.include_prompts_in_context = True
        self.cursor_toast_enabled = True
        self.cursor_toast_seconds = 4.0
        self.stt_model = "gigaam-v3-e2e-ctc"
        self.stt_prefer_int8 = True
        self.font_family = "Consolas"
        self.font_size = 15
        self.hotkeys = {}

        self.load_presets_config()

        self.is_pinned = False
        self.is_compact_mode = False
        self.is_batch_mode = False
        self.is_auto_watch = False
        self._stt_ptt_active = False
        self._last_clipboard_hash = None
        self._last_clipboard_seq = None
        self._auto_watch_after_id = None
        self._hint_after_id = None
        self._pulse_after_id = None
        self._full_geometry_backup = None
        self.history = HistoryManager(max_items=self.history_limit)

        self.title(f"VibeCode Helper v{self.app_version}")
        self.apply_saved_geometry()
        self.minsize(720, 400)

        self.setup_ui()
        apply_app_color_theme(self, self.appearance_mode)
        self.bind_universal_hotkeys()
        self._start_resource_monitor()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        logger.info(
            f"Запуск VibeCode Helper v{self.app_version}. Корень: {self.project_root}"
        )

        git_msg = ensure_gitignore(Path(self.project_root), f"{self.app_dir.name}/")
        if git_msg:
            self.log(git_msg)

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.tabview = ctk.CTkTabview(
            self,
            corner_radius=10,
            command=self.on_tab_changed,
        )
        self.tabview.grid(row=0, column=0, padx=10, pady=(4, 4), sticky="nsew")

        self.resource_status_bar = ctk.CTkFrame(
            self,
            height=26,
            fg_color=("#e3eaf2", "#20262e"),
            border_width=1,
            border_color=("#b0c4de", "#334155"),
            corner_radius=6,
        )
        self.resource_status_bar.grid(row=1, column=0, padx=10, pady=(0, 6), sticky="ew")

        self.resource_status_label = ctk.CTkLabel(
            self.resource_status_bar,
            text="⚡ CPU: —   |   🧠 RAM: —   |   💾 SSD: —   |   ↩ История: —",
            font=("Consolas", 11, "bold"),
            text_color=("#0f172a", "#e2e8f0"),
            anchor="w",
        )
        self.resource_status_label.pack(side="left", padx=10, pady=3)

        self.tab_main = self.tabview.add(TAB_MAIN)
        self.tab_context = self.tabview.add(TAB_CONTEXT)
        self.tab_prompts = self.tabview.add(TAB_PROMPTS)
        self.tab_tokens = self.tabview.add(TAB_TOKENS)
        self.tab_notepad = self.tabview.add(TAB_NOTEPAD)
        self.tab_scripts = self.tabview.add(TAB_SCRIPTS)
        self.tab_settings = self.tabview.add(TAB_SETTINGS)
        self.tab_help = self.tabview.add(TAB_HELP)

        self.build_main_tab()
        self.build_context_tab()
        self.build_prompts_tab()
        self.build_tokens_tab()
        self.build_notepad_tab()
        self.build_scripts_tab()
        self.build_settings_tab()
        self.build_help_tab()

        self.mini_frame = build_mini_mode_frame(self)

    def _start_resource_monitor(self):
        self._resource_monitor = AppResourceMonitor(self)
        self._resource_monitor_after_id = None
        self._tick_resource_monitor()

    def _tick_resource_monitor(self):
        if getattr(self, "_is_closing", False):
            return
        if not getattr(self, "is_compact_mode", False) and hasattr(self, "_resource_monitor"):
            self._resource_monitor.refresh_async()
        self._resource_monitor_after_id = self.after(2000, self._tick_resource_monitor)

    def on_tab_changed(self):
        current_tab = self.tabview.get()
        if current_tab != TAB_TOKENS:
            self.clear_token_analyzer()
        if current_tab == TAB_CONTEXT:
            self.refresh_all_presets_stats()
        else:
            self.clear_all_preset_selections()

    def get_root_display_text(self) -> str:
        text = self.project_root
        return text if len(text) <= 52 else "..." + text[-49:]

    def log(self, message: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

        short = message.splitlines()[0].strip()
        if len(short) > 46:
            short = short[:43] + "..."
        color = ("#c62828", "#ef5350") if "[ОШИБКА]" in short else ("#2e7d32", "#81c784")
        self.mini_status_label.configure(text=short, text_color=color)

    def select_project_root(self):
        folder = filedialog.askdirectory(initialdir=self.project_root)
        if folder:
            self.project_root = str(Path(folder).resolve())
            self.root_label.configure(text=f"Корень: {self.get_root_display_text()}")
            self.settings_root_label.configure(text=self.project_root)
            self.history.clear()
            self.render_history_list()
            self.refresh_all_presets_stats(debounced=False)
            self.log(f"[INFO] Рабочая папка изменена: {self.project_root}")
            logger.info(f"Смена рабочей директории (в рамках сессии): {self.project_root}")

    def change_font_family(self, choice: str):
        self.font_family = choice
        self.save_presets_config()
        self.apply_font_settings()

    def change_font_size(self, value: float):
        new_size = int(round(value))
        if new_size == self.font_size:
            return
        self.font_size = new_size
        self.font_size_label.configure(text=f"{self.font_size} px")

        if getattr(self, "_font_size_after_id", None) is not None:
            self.after_cancel(self._font_size_after_id)
        self._font_size_after_id = self.after(150, self._commit_font_size)

    def _commit_font_size(self):
        self._font_size_after_id = None
        if getattr(self, "_is_closing", False):
            return
        self.save_presets_config()
        self.apply_font_settings()

    def apply_font_settings(self):
        self.root_label.configure(font=(self.font_family, 13, "bold"))
        self.path_entry.configure(font=(self.font_family, self.font_size))
        self.log_box.configure(font=(self.font_family, max(11, self.font_size - 2)))
        if hasattr(self, "token_textbox"):
            self.token_textbox.configure(font=(self.font_family, max(11, self.font_size - 2)))
        if hasattr(self, "notepad_textbox"):
            self.notepad_textbox.configure(font=(self.font_family, self.font_size))
        if hasattr(self, "scripts_output_box"):
            self.scripts_output_box.configure(font=(self.font_family, max(11, self.font_size - 2)))
        if hasattr(self, "render_help_tree"):
            self.render_help_tree()
