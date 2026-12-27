import re
import customtkinter as ctk
from .settings_widgets import build_settings_tab_layout


class SettingsTabMixin:
    """Логика и обработчики вкладки «⚙ Настройки»."""

    def build_settings_tab(self):
        build_settings_tab_layout(self)

    def change_theme(self, choice: str):
        self.appearance_mode = "light" if "Светлая" in choice else "dark"
        ctk.set_appearance_mode(self.appearance_mode)
        self.save_presets_config()
        label = "светлая" if self.appearance_mode == "light" else "тёмная"
        self.log(f"[INFO] Включена {label} тема оформления.")

    def change_history_limit(self, value: float):
        self.history_limit = int(round(value))
        self.history_limit_label.configure(text=f"{self.history_limit} действ.")
        self.history_header_label.configure(text=f"История изменений (до {self.history_limit}):")
        self.history.set_limit(self.history_limit)
        self.render_history_list()
        self.save_presets_config()

    def change_marker_search_lines(self, value: float):
        self.marker_search_lines = int(round(value))
        self.marker_lines_label.configure(text=f"{self.marker_search_lines} стр.")
        self.save_presets_config()

    def save_corrupt_markers_from_ui(self):
        raw = self.corrupt_markers_entry.get()
        items = [x.strip() for x in re.split(r"[,;\n]+", raw) if x.strip()]
        self.corrupt_markers = items
        self.save_presets_config()
        self.corrupt_status_label.configure(text="✔ Сохранено")
        self.after(2500, lambda: self.corrupt_status_label.configure(text=""))
        self.log(f"[НАСТРОЙКИ] Обновлены стоп-фразы разрыва разметки ({len(items)} шт.)")