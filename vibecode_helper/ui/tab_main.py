import os
import subprocess
import sys
from pathlib import Path
import customtkinter as ctk

from ..file_ops import resolve_safe_target
from ..history import HistoryEntry
from .history_card import create_history_row
from .main_actions import (
    execute_delete_file,
    execute_paste_code,
    fill_path_from_clipboard,
)
from .main_widgets import build_main_tab_layout


class MainTabMixin:
    """Логика и обработчики вкладки «Главная»."""

    def build_main_tab(self):
        build_main_tab_layout(self)
        self.render_history_list()

    def render_history_list(self):
        for widget in self.history_scroll.winfo_children():
            widget.destroy()

        if not self.history.entries:
            ctk.CTkLabel(
                self.history_scroll,
                text="Пока нет изменений файлов",
                font=("Consolas", 12),
                text_color=("gray45", "gray60"),
            ).grid(row=0, column=0, pady=24)
            return

        for idx, entry in enumerate(self.history.entries):
            create_history_row(
                parent=self.history_scroll,
                row_idx=idx,
                entry=entry,
                on_revert=self.on_revert_history_entry,
                on_toggle_expand=self.on_toggle_history_entry_expand,
                on_revert_batch_item=self.on_revert_batch_item_entry,
                on_copy_error_report=self.on_copy_history_error_report,
                on_open_in_explorer=self.on_open_history_file_in_explorer,
                on_open_in_notepad=self.on_open_history_file_in_notepad,
            )

    def on_open_history_file_in_explorer(self, project_root: str, rel_path: str):
        target = resolve_safe_target(project_root, rel_path)
        if target is None:
            self.log(f"[ОШИБКА] Небезопасный путь: {rel_path}")
            return

        if target.exists():
            if sys.platform == "win32":
                subprocess.Popen(["explorer", "/select,", os.path.normpath(str(target))])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target.parent)])
            return

        # Если сам файл удалён/откачен — открываем ближайшую существующую родительскую папку
        fallback_dir = target.parent
        root_path = Path(project_root).resolve()
        while fallback_dir != root_path and not fallback_dir.exists():
            fallback_dir = fallback_dir.parent

        if fallback_dir.exists():
            if sys.platform == "win32":
                subprocess.Popen(["explorer", os.path.normpath(str(fallback_dir))])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(fallback_dir)])
            else:
                subprocess.Popen(["xdg-open", str(fallback_dir)])
            self.log(f"[INFO] Файл {rel_path} отсутствует, открыта папка: {fallback_dir}")
        else:
            self.log(f"[ОШИБКА] Файл и папка не найдены: {rel_path}")

    def on_open_history_file_in_notepad(self, project_root: str, rel_path: str):
        target = resolve_safe_target(project_root, rel_path)
        if target is None:
            self.log(f"[ОШИБКА] Небезопасный путь: {rel_path}")
            return

        if not target.exists() or not target.is_file():
            self.log(f"[ОШИБКА] Файл не найден на диске: {rel_path}")
            return

        if hasattr(self, "load_path_into_notepad"):
            self.load_path_into_notepad(target, switch_tab=True)

    def on_copy_history_error_report(self, entry: HistoryEntry):
        if not entry.error_report:
            return
        self.clipboard_clear()
        self.clipboard_append(entry.error_report)
        self.update()
        self.log("[INFO] Отчёт об ошибках скопирован в буфер для отправки ИИ.")

    def on_toggle_history_entry_expand(self, entry: HistoryEntry):
        entry.expanded = not entry.expanded
        self.render_history_list()

    def on_revert_batch_item_entry(self, entry: HistoryEntry, item_index: int):
        ok, msg = self.history.revert_batch_item(entry, item_index)
        self.log(msg)
        self.render_history_list()

    def clear_history_list(self):
        if not self.history.entries:
            return
        self.history.clear()
        self.render_history_list()
        self.log("[INFO] Список истории изменений очищен.")

    def clear_info_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    def on_revert_history_entry(self, entry: HistoryEntry):
        ok, msg = self.history.revert(entry)
        self.log(msg)
        self.render_history_list()

    def copy_project_root(self):
        self.clipboard_clear()
        self.clipboard_append(self.project_root)
        self.update()
        self.copy_root_btn.configure(text="✔")
        self.after(1500, lambda: self.copy_root_btn.configure(text="📋"))
        self.log(f"[INFO] Путь корня скопирован в буфер: {self.project_root}")

    def show_entry_hint(self, text: str, duration_ms: int = 2500):
        if self._hint_after_id is not None:
            self.after_cancel(self._hint_after_id)
        self.entry_hint_label.configure(text=text)
        self._hint_after_id = self.after(
            duration_ms, lambda: self.entry_hint_label.configure(text="")
        )

    def on_entry_click(self, _event):
        fill_path_from_clipboard(self)

    def paste_code_to_file(self):
        execute_paste_code(self)

    def delete_target_file(self):
        execute_delete_file(self)
