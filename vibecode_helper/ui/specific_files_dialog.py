import customtkinter as ctk
from loguru import logger

from ..clipboard_files import copy_text_as_file_to_clipboard
from ..context_builder import (
    extract_existing_files_from_text,
    generate_specific_files_payload,
)
from ..token_estimator import format_number_spaced
from .context_stats_worker import _append_prompts_if_enabled
from .specific_files_widgets import build_specific_files_dialog_ui


class SpecificFilesDialog(ctk.CTkToplevel):
    """Модальное окно для парсинга и копирования конкретных файлов из текста ответа ИИ."""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent_app = parent
        self._parse_after_id = None
        self._detected_paths: list[str] = []

        self.title("🎯 Точечный выбор файлов для контекста")
        self.geometry("560x440")
        self.minsize(480, 360)

        if getattr(parent, "is_pinned", False):
            self.attributes("-topmost", True)

        self.transient(parent)
        self.grab_set()
        build_specific_files_dialog_ui(self)
        self.after(50, self.input_box.focus_set)

    def _on_input_changed(self, _event=None):
        if self._parse_after_id is not None:
            self.after_cancel(self._parse_after_id)
        self._parse_after_id = self.after(150, self.refresh_detected_files)

    def paste_from_clipboard(self):
        try:
            clip = self.parent_app.clipboard_get()
        except Exception:
            clip = ""
        if clip:
            self.input_box.delete("1.0", "end")
            self.input_box.insert("1.0", clip)
            self.refresh_detected_files()

    def clear_text(self):
        self.input_box.delete("1.0", "end")
        self.refresh_detected_files()

    def _build_current_payload(self) -> tuple[bool, str, dict]:
        ok, payload_or_err, stats = generate_specific_files_payload(
            project_root=self.parent_app.project_root,
            rel_paths=self._detected_paths,
        )
        if not ok:
            return False, payload_or_err, {}

        include_prompts = bool(getattr(self.parent_app, "include_prompts_in_context", False))
        prompts = getattr(self.parent_app, "prompts", [])
        final_payload, final_stats = _append_prompts_if_enabled(
            payload_or_err, stats, include_prompts, prompts
        )
        return True, final_payload, final_stats

    def refresh_detected_files(self):
        self._parse_after_id = None
        if not self.winfo_exists():
            return

        raw_text = self.input_box.get("1.0", "end-1c")
        self._detected_paths = extract_existing_files_from_text(
            self.parent_app.project_root, raw_text
        )

        if not self._detected_paths:
            self.summary_label.configure(
                text="Существующих файлов в тексте не найдено (0 шт.)",
                text_color=("#c62828", "#ef5350") if raw_text.strip() else ("gray40", "gray65"),
            )
            self.files_preview_label.configure(text="—")
            return

        ok, _, stats = self._build_current_payload()
        if ok:
            tok_fmt = format_number_spaced(stats["tokens"])
            lines_fmt = format_number_spaced(stats["lines"])
            prompts_note = (
                f" + {stats['prompts_count']} промпт."
                if stats.get("prompts_count")
                else ""
            )
            self.summary_label.configure(
                text=f"✔ Найдено файлов: {len(self._detected_paths)}{prompts_note} | ≈ {tok_fmt} ток. | {lines_fmt} стр.",
                text_color=("#2e7d32", "#81c784"),
            )
        else:
            self.summary_label.configure(
                text=f"Найдено путей: {len(self._detected_paths)} (ошибка чтения)",
                text_color=("#c62828", "#ef5350"),
            )

        preview_items = self._detected_paths[:8]
        preview_str = ", ".join(preview_items)
        if len(self._detected_paths) > 8:
            preview_str += f" ... (+{len(self._detected_paths) - 8})"
        self.files_preview_label.configure(text=preview_str)

    def copy_detected_files(self, as_file: bool):
        self.refresh_detected_files()
        ok, payload_or_err, stats = self._build_current_payload()
        if not ok:
            self.summary_label.configure(
                text=f"✖ {payload_or_err}",
                text_color=("#c62828", "#ef5350"),
            )
            return

        prompts_added = stats.get("prompts_count", 0)
        prompts_suffix = f" + {prompts_added} промпт." if prompts_added else ""

        if as_file:
            ok_file, info_or_err = copy_text_as_file_to_clipboard(
                self.parent_app.app_dir,
                f"selected_{stats['files']}_files",
                payload_or_err,
            )
            if not ok_file:
                self.summary_label.configure(
                    text=f"✖ {info_or_err}",
                    text_color=("#c62828", "#ef5350"),
                )
                return

            status_short = f"✔ Файл в буфере: {info_or_err}{prompts_suffix} (~{stats['tokens']} ток.)"
            log_msg = (
                f"[ТОЧЕЧНЫЕ ФАЙЛЫ -> ФАЙЛ] ({info_or_err}){prompts_suffix}: "
                f"{stats['files']} файлов, {stats['lines']} строк (~{stats['tokens']} токенов)"
            )
            logger.info(
                f"SPECIFIC_FILES_COPIED_AS_FILE | file={info_or_err} | "
                f"files={stats['files']} | lines={stats['lines']} | prompts={prompts_added}"
            )
        else:
            self.parent_app.clipboard_clear()
            self.parent_app.clipboard_append(payload_or_err)
            self.parent_app.update()

            status_short = f"✔ Текст в буфере: {stats['files']} ф.{prompts_suffix} (~{stats['tokens']} ток.)"
            log_msg = (
                f"[ТОЧЕЧНЫЕ ФАЙЛЫ -> ТЕКСТ]{prompts_suffix}: {stats['files']} файлов, "
                f"{stats['lines']} строк (~{stats['tokens']} токенов)"
            )
            logger.info(
                f"SPECIFIC_FILES_COPIED_AS_TEXT | files={stats['files']} | "
                f"lines={stats['lines']} | chars={stats['chars']} | prompts={prompts_added}"
            )

        self.parent_app.log(log_msg)
        if hasattr(self.parent_app, "context_status_label"):
            self.parent_app.context_status_label.configure(
                text=status_short, text_color=("#2e7d32", "#81c784")
            )
            self.parent_app.after(
                4500, lambda: self.parent_app.context_status_label.configure(text="")
            )

        self.destroy()
