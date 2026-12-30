import re
import customtkinter as ctk
from ..config import sanitize_tag_prefix
from .hotkeys_dialog import DEFAULT_HOTKEYS, HotkeysDialog
from .settings_widgets import build_settings_tab_layout


class SettingsTabMixin:
    """Логика и обработчики вкладки «⚙ Настройки»."""

    def build_settings_tab(self):
        self._history_limit_after_id = None
        self._marker_lines_after_id = None
        self._font_size_after_id = None
        self._toast_sec_after_id = None
        build_settings_tab_layout(self)

    def open_hotkeys_dialog(self):
        """Открывает модальное окно настройки горячих клавиш."""
        dlg = HotkeysDialog(self)
        self.wait_window(dlg)

    def refresh_hotkeys_summary(self):
        if hasattr(self, "hotkeys_summary_label") and self.hotkeys_summary_label.winfo_exists():
            hk = getattr(self, "hotkeys", DEFAULT_HOTKEYS)
            summary_text = (
                f"🎙 {hk.get('stt_ptt', 'Ctrl+Space')} | "
                f"🗕 {hk.get('toggle_compact', 'Ctrl+M')} | "
                f"📦 {hk.get('toggle_batch', 'Ctrl+B')} | "
                f"⚡ {hk.get('toggle_auto_watch', 'Ctrl+E')} | "
                f"📌 {hk.get('toggle_pin', 'Ctrl+T')}"
            )
            self.hotkeys_summary_label.configure(text=summary_text)

    def toggle_cursor_toast_setting(self):
        self.cursor_toast_enabled = bool(self.cursor_toast_var.get())
        if hasattr(self, "cursor_toast_slider") and self.cursor_toast_slider.winfo_exists():
            self.cursor_toast_slider.configure(
                state="normal" if self.cursor_toast_enabled else "disabled"
            )
        if hasattr(self, "cursor_toast_sec_label") and self.cursor_toast_sec_label.winfo_exists():
            self.cursor_toast_sec_label.configure(
                text_color=("gray20", "gray85")
                if self.cursor_toast_enabled
                else ("gray50", "gray50")
            )
        self.save_presets_config()
        state_lbl = "включён" if self.cursor_toast_enabled else "выключен"
        self.log(f"[НАСТРОЙКИ] Всплывающий алерт у курсора: {state_lbl}.")

    def change_cursor_toast_seconds(self, value: float):
        new_sec = float(int(round(value)))
        if new_sec == getattr(self, "cursor_toast_seconds", 4.0):
            return
        self.cursor_toast_seconds = new_sec
        if hasattr(self, "cursor_toast_sec_label") and self.cursor_toast_sec_label.winfo_exists():
            self.cursor_toast_sec_label.configure(text=f"{int(new_sec)} сек.")

        if getattr(self, "_toast_sec_after_id", None) is not None:
            self.after_cancel(self._toast_sec_after_id)
        self._toast_sec_after_id = self.after(150, self._commit_cursor_toast_seconds)

    def _commit_cursor_toast_seconds(self):
        self._toast_sec_after_id = None
        if getattr(self, "_is_closing", False):
            return
        self.save_presets_config()

    def change_theme(self, choice: str):
        self.appearance_mode = "light" if "Светлая" in choice else "dark"
        ctk.set_appearance_mode(self.appearance_mode)
        self.save_presets_config()
        label = "светлая" if self.appearance_mode == "light" else "тёмная"
        self.log(f"[INFO] Включена {label} тема оформления.")

    def change_history_limit(self, value: float):
        new_limit = int(round(value))
        if new_limit == self.history_limit:
            return
        self.history_limit = new_limit
        self.history_limit_label.configure(text=f"{self.history_limit} действ.")
        self.history_header_label.configure(text=f"История изменений (до {self.history_limit}):")

        if self._history_limit_after_id is not None:
            self.after_cancel(self._history_limit_after_id)
        self._history_limit_after_id = self.after(150, self._commit_history_limit)

    def _commit_history_limit(self):
        self._history_limit_after_id = None
        if getattr(self, "_is_closing", False):
            return
        self.history.set_limit(self.history_limit)
        self.render_history_list()
        self.save_presets_config()

    def change_marker_search_lines(self, value: float):
        new_lines = int(round(value))
        if new_lines == self.marker_search_lines:
            return
        self.marker_search_lines = new_lines
        self.marker_lines_label.configure(text=f"{self.marker_search_lines} стр.")

        if self._marker_lines_after_id is not None:
            self.after_cancel(self._marker_lines_after_id)
        self._marker_lines_after_id = self.after(150, self._commit_marker_search_lines)

    def _commit_marker_search_lines(self):
        self._marker_lines_after_id = None
        if getattr(self, "_is_closing", False):
            return
        self.save_presets_config()

    def save_corrupt_markers_from_ui(self):
        raw = self.corrupt_markers_entry.get()
        items = [x.strip() for x in re.split(r"[,;\n]+", raw) if x.strip()]
        self.corrupt_markers = items
        self.save_presets_config()
        self.corrupt_status_label.configure(text="✔ Сохранено")
        self.after(2500, lambda: self.corrupt_status_label.configure(text=""))
        self.log(f"[НАСТРОЙКИ] Обновлены стоп-фразы разрыва разметки ({len(items)} шт.)")

    def save_tag_prefix_from_ui(self):
        raw = self.tag_prefix_entry.get()
        clean_prefix = sanitize_tag_prefix(raw)
        self.tag_prefix = clean_prefix

        self.tag_prefix_entry.delete(0, "end")
        self.tag_prefix_entry.insert(0, clean_prefix)
        self.tag_preview_label.configure(
            text=f"Текущий формат: <{clean_prefix}.start> / <{clean_prefix}.file:...> / <{clean_prefix}.end>"
        )

        self.prompts = self._ensure_system_prompts(self.prompts)
        self.save_presets_config(force=True)
        if hasattr(self, "render_prompt_cards"):
            self.render_prompt_cards()

        self.tag_prefix_status_label.configure(text="✔ Обновлено")
        self.after(2500, lambda: self.tag_prefix_status_label.configure(text=""))
        self.log(f"[НАСТРОЙКИ] Установлен префикс тегов: <{clean_prefix}.*> (системный промпт обновлён)")
