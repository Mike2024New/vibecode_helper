import uuid
from pathlib import Path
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
from ..stt_engine import LocalSTTEngine
from .auto_watch import AutoWatchMixin
from .hotkey_bindings import (
    TAB_CONTEXT,
    TAB_MAIN,
    TAB_NOTEPAD,
    TAB_PROMPTS,
    TAB_SETTINGS,
    TAB_TOKENS,
)
from .mini_bar import build_mini_mode_frame
from .tab_context import ContextTabMixin
from .tab_main import MainTabMixin
from .tab_notepad import NotepadTabMixin
from .tab_prompts import PromptsTabMixin
from .tab_settings import SettingsTabMixin
from .tab_tokens import TokensTabMixin
from .window_modes import WindowModesMixin
from .window_state import WindowStateMixin

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

MAX_LOG_LINES = 400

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
        self.is_batch_mode = False
        self._auto_watch_after_id = None
        self._last_clipboard_hash: str | None = None
        self._pulse_after_id = None
        self._full_geometry_backup: str | None = None
        self._last_mini_status: tuple[str, tuple[str, str]] | None = None
        self.session_id = uuid.uuid4().hex[:8]

        self.font_family = "Consolas"
        self.font_size = 15
        self.appearance_mode = "dark"
        self.history_limit = 10
        self.marker_search_lines = 20
        self.include_prompts_in_context = True
        self.stt_model = "gigaam-v3-e2e-ctc"
        self.stt_prefer_int8 = True
        self.window_geometry: str | None = None
        self._hint_after_id = None

        self.presets: list[dict] = []
        self.global_excludes: list[str] = []
        self.prompts: list[dict] = []
        self.load_presets_config()

        self.stt_engine = LocalSTTEngine(self.app_dir / "models")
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

        self.tab_main = self.tabview.add(TAB_MAIN)
        self.tab_context = self.tabview.add(TAB_CONTEXT)
        self.tab_prompts = self.tabview.add(TAB_PROMPTS)
        self.tab_tokens = self.tabview.add(TAB_TOKENS)
        self.tab_notepad = self.tabview.add(TAB_NOTEPAD)
        self.tab_settings = self.tabview.add(TAB_SETTINGS)

        self.build_main_tab()
        self.build_context_tab()
        self.build_prompts_tab()
        self.build_tokens_tab()
        self.build_notepad_tab()
        self.build_settings_tab()

        self.mini_frame = build_mini_mode_frame(self)

    def on_tab_changed(self):
        current_tab = self.tabview.get()
        if current_tab != TAB_TOKENS:
            self.clear_token_analyzer()
        if current_tab == TAB_CONTEXT:
            self.refresh_all_presets_stats()
        else:
            self.clear_all_preset_selections()

    def log(self, message: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message + "\n")

        total_lines = int(self.log_box.index("end-1c").split(".")[0])
        if total_lines > MAX_LOG_LINES:
            excess = total_lines - MAX_LOG_LINES
            self.log_box.delete("1.0", f"{excess + 1}.0")

        self.log_box.see("end")
        self.log_box.configure(state="disabled")

        if hasattr(self, "mini_status_label"):
            first_line = message.splitlines()[0] if message else ""
            short_msg = first_line if len(first_line) <= 34 else first_line[:31] + "..."
            color = (
                ("#c62828", "#ef5350")
                if ("[ОШИБКА]" in first_line or "[ПРЕДУПРЕЖДЕНИЕ]" in first_line)
                else ("#2e7d32", "#81c784")
            )
            status_state = (short_msg, color)
            if status_state != self._last_mini_status:
                self._last_mini_status = status_state
                self.mini_status_label.configure(text=short_msg, text_color=color)
