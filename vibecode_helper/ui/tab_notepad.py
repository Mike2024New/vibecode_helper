from pathlib import Path
from tkinter import filedialog, messagebox
from loguru import logger

from ..clipboard_files import copy_text_as_file_to_clipboard
from ..token_estimator import (
    estimate_tokens_smart,
    format_bytes_human,
    format_number_spaced,
)
from .hotkey_bindings import TAB_NOTEPAD
from .notepad_stt import NotepadSTTMixin
from .notepad_widgets import build_notepad_tab_layout
from .prompt_card import format_selected_prompts


class NotepadTabMixin(NotepadSTTMixin):
    """Логика и обработчики вкладки «📝 Блокнот»."""

    def build_notepad_tab(self):
        self._notepad_recalc_after_id = None
        self._notepad_status_after_id = None
        self._stt_busy = False
        build_notepad_tab_layout(self)

    def _on_notepad_key_release(self, _event=None):
        if getattr(self, "_notepad_recalc_after_id", None) is not None:
            self.after_cancel(self._notepad_recalc_after_id)
        self._notepad_recalc_after_id = self.after(150, self._run_notepad_recalc)

    def _run_notepad_recalc(self):
        self._notepad_recalc_after_id = None
        if getattr(self, "_is_closing", False):
            return
        self.recalculate_notepad_stats()

    def recalculate_notepad_stats(self):
        raw_text = self.notepad_textbox.get("1.0", "end-1c")
        tokens, _, _ = estimate_tokens_smart(raw_text)

        chars_total = len(raw_text)
        lines_total = raw_text.count("\n") + 1 if raw_text else 0
        words_total = len(raw_text.split()) if raw_text else 0
        bytes_total = len(raw_text.encode("utf-8", errors="replace"))

        summary = (
            f"≈ {format_number_spaced(tokens)} ток. | "
            f"{format_number_spaced(chars_total)} симв. | "
            f"{format_number_spaced(lines_total)} стр. | "
            f"{format_number_spaced(words_total)} слов | "
            f"{format_bytes_human(bytes_total)}"
        )
        self.notepad_stats_label.configure(text=summary)

    def _set_notepad_status(
        self, text: str, is_error: bool = False, persistent: bool = False
    ):
        if getattr(self, "_notepad_status_after_id", None) is not None:
            self.after_cancel(self._notepad_status_after_id)
            self._notepad_status_after_id = None

        color = ("#c62828", "#ef5350") if is_error else ("#2e7d32", "#81c784")
        self.notepad_status_label.configure(text=text, text_color=color)
        if not persistent:
            self._notepad_status_after_id = self.after(
                4000,
                lambda: self.notepad_status_label.configure(
                    text="Введите текст или нажмите 🎙 для голосового ввода",
                    text_color=("gray40", "gray65"),
                ),
            )

    def paste_clipboard_to_notepad(self):
        try:
            clip = self.clipboard_get()
        except Exception:
            clip = ""

        if not clip:
            self._set_notepad_status("⚠ В буфере обмена нет текста", is_error=True)
            return

        current = self.notepad_textbox.get("1.0", "end-1c")
        if current.strip():
            sep = "" if current.endswith("\n") else "\n"
            self.notepad_textbox.insert("end", f"{sep}{clip}")
        else:
            self.notepad_textbox.delete("1.0", "end")
            self.notepad_textbox.insert("1.0", clip)

        self.recalculate_notepad_stats()
        self._set_notepad_status("✔ Текст добавлен из буфера обмена")

    def open_file_in_notepad(self):
        if self.is_pinned:
            self.attributes("-topmost", False)

        file_path_str = filedialog.askopenfilename(
            title="Открыть файл в блокноте",
            initialdir=self.project_root,
        )

        if self.is_pinned:
            self.attributes("-topmost", True)

        if not file_path_str:
            return

        self.load_path_into_notepad(Path(file_path_str), switch_tab=False)

    def load_path_into_notepad(self, file_path: Path, switch_tab: bool = True) -> bool:
        """Загружает текстовый файл с диска в редактор блокнота."""
        if not file_path.exists() or not file_path.is_file():
            self.log(f"[БЛОКНОТ] Файл не найден: {file_path.name}")
            return False

        try:
            raw_bytes = file_path.read_bytes()
            if b"\x00" in raw_bytes[:4096]:
                messagebox.showwarning(
                    "Бинарный файл",
                    "Выбранный файл является бинарным и не может быть открыт в блокноте.",
                    parent=self,
                )
                return False
            text = raw_bytes.decode("utf-8", errors="replace").replace("\r\n", "\n")
        except Exception as e:
            messagebox.showerror("Ошибка чтения", f"Не удалось прочитать файл:\n{e}", parent=self)
            return False

        if switch_tab and hasattr(self, "tabview"):
            self.tabview.set(TAB_NOTEPAD)

        self.notepad_textbox.delete("1.0", "end")
        self.notepad_textbox.insert("1.0", text)
        self.recalculate_notepad_stats()
        self._set_notepad_status(f"✔ Открыт файл: {file_path.name}")
        self.log(f"[БЛОКНОТ] Открыт файл: {file_path.name}")
        return True

    def append_prompts_to_notepad(self):
        prompts_block, count = format_selected_prompts(getattr(self, "prompts", []))
        if count <= 0:
            self._set_notepad_status(
                "⚠ На вкладке «💬 Промпты» не выбрано ни одного промпта", is_error=True
            )
            return

        current = self.notepad_textbox.get("1.0", "end-1c")
        if current.strip():
            self.notepad_textbox.insert("end", f"\n\n{prompts_block}\n")
        else:
            self.notepad_textbox.delete("1.0", "end")
            self.notepad_textbox.insert("1.0", f"{prompts_block}\n")

        self.recalculate_notepad_stats()
        self._set_notepad_status(f"✔ Добавлено активных промптов: {count}")

    def clear_notepad(self):
        if getattr(self, "_notepad_recalc_after_id", None) is not None:
            self.after_cancel(self._notepad_recalc_after_id)
            self._notepad_recalc_after_id = None

        self.notepad_textbox.delete("1.0", "end")
        self.recalculate_notepad_stats()
        self._set_notepad_status("✔ Блокнот очищен")

    def copy_notepad_content(self, as_file: bool = False):
        raw_text = self.notepad_textbox.get("1.0", "end-1c")
        if not raw_text.strip():
            self._set_notepad_status("⚠ Блокнот пуст — нечего копировать", is_error=True)
            return

        tokens, _, _ = estimate_tokens_smart(raw_text)
        lines_total = raw_text.count("\n") + 1

        if as_file:
            ok_file, info_or_err = copy_text_as_file_to_clipboard(
                self.app_dir, "notepad_note", raw_text
            )
            if not ok_file:
                self._set_notepad_status(f"✖ {info_or_err}", is_error=True)
                return

            self._set_notepad_status(
                f"✔ Файл в буфере: {info_or_err} (~{format_number_spaced(tokens)} ток.)"
            )
            self.log(
                f"[БЛОКНОТ -> ФАЙЛ] ({info_or_err}): {lines_total} строк (~{tokens} токенов)"
            )
            logger.info(
                f"NOTEPAD_COPIED_AS_FILE | file={info_or_err} | lines={lines_total} | chars={len(raw_text)}"
            )
            return

        self.clipboard_clear()
        self.clipboard_append(raw_text)
        self.update()

        self._set_notepad_status(
            f"✔ Текст скопирован в буфер (~{format_number_spaced(tokens)} ток.)"
        )
        self.log(
            f"[БЛОКНОТ -> ТЕКСТ]: {lines_total} строк (~{tokens} токенов)"
        )
        logger.info(
            f"NOTEPAD_COPIED_AS_TEXT | lines={lines_total} | chars={len(raw_text)}"
        )
