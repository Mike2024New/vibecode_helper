from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk

from ..token_estimator import (
    estimate_tokens_smart,
    format_bytes_human,
    format_number_spaced,
)
from .tokens_widgets import build_limits_panel, build_metrics_panel
from .tooltips import attach_tooltip


class TokensTabMixin:
    """Логика и интерфейс вкладки «📊 Токены» (анализатор буфера обмена, файлов и текста)."""

    def build_tokens_tab(self):
        self._token_recalc_after_id = None
        self.tab_tokens.grid_columnconfigure(0, weight=1)
        self.tab_tokens.grid_rowconfigure(2, weight=1)

        top_row = ctk.CTkFrame(self.tab_tokens, fg_color="transparent")
        top_row.grid(row=0, column=0, padx=8, pady=(4, 6), sticky="ew")

        ctk.CTkLabel(
            top_row,
            text="Анализатор текста и токенов:",
            font=("Arial", 13, "bold"),
        ).pack(side="left")

        clear_btn = ctk.CTkButton(
            top_row,
            text="Очистить",
            width=80,
            height=30,
            font=("Arial", 12),
            fg_color=("gray78", "#3a3a3a"),
            hover_color=("gray68", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.clear_token_analyzer,
        )
        clear_btn.pack(side="right", padx=(6, 0))
        attach_tooltip(clear_btn, "Очистить поле анализатора токенов")

        open_file_btn = ctk.CTkButton(
            top_row,
            text="📂 Открыть файл",
            width=130,
            height=30,
            font=("Arial", 12, "bold"),
            fg_color="#2e7d32",
            hover_color="#1b5e20",
            command=self.load_file_to_token_analyzer,
        )
        open_file_btn.pack(side="right", padx=(6, 0))
        attach_tooltip(open_file_btn, "Выбрать текстовый файл с диска для подсчёта токенов")

        clip_btn = ctk.CTkButton(
            top_row,
            text="📋 Взять из буфера",
            width=150,
            height=30,
            font=("Arial", 12, "bold"),
            fg_color="#1565C0",
            hover_color="#0D47A1",
            command=self.load_clipboard_to_token_analyzer,
        )
        clip_btn.pack(side="right")
        attach_tooltip(clip_btn, "Загрузить содержимое буфера обмена и оценить его объём")

        self.metric_labels = build_metrics_panel(self.tab_tokens)

        body_split = ctk.CTkFrame(self.tab_tokens, fg_color="transparent")
        body_split.grid(row=2, column=0, padx=8, pady=(0, 6), sticky="nsew")
        body_split.grid_columnconfigure(0, weight=3)
        body_split.grid_columnconfigure(1, weight=2)
        body_split.grid_rowconfigure(0, weight=1)

        self.token_textbox = ctk.CTkTextbox(
            body_split,
            font=(self.font_family, max(11, self.font_size - 2)),
            corner_radius=6,
        )
        self.token_textbox.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        self.token_textbox.bind("<KeyRelease>", self._on_token_text_key_release)

        self.limit_bars, self.lang_ratio_label = build_limits_panel(body_split)

    def _on_token_text_key_release(self, _event=None):
        """Откладывает пересчёт токенов при ручном вводе (debounce 180 мс)."""
        if getattr(self, "_token_recalc_after_id", None) is not None:
            self.after_cancel(self._token_recalc_after_id)
        self._token_recalc_after_id = self.after(180, self._run_scheduled_token_recalc)

    def _run_scheduled_token_recalc(self):
        self._token_recalc_after_id = None
        if getattr(self, "_is_closing", False):
            return
        self.recalculate_tokens()

    def load_text_to_token_analyzer(self, text: str, source_name: str | None = None):
        """Программно загружает текст в анализатор и мгновенно пересчитывает метрики."""
        if getattr(self, "_token_recalc_after_id", None) is not None:
            self.after_cancel(self._token_recalc_after_id)
            self._token_recalc_after_id = None

        self.token_textbox.delete("1.0", "end")
        if text:
            self.token_textbox.insert("1.0", text)
        self.recalculate_tokens()
        if source_name:
            self.log(f"[ТОКЕНЫ] Загружен контекст шаблона: «{source_name}»")

    def load_clipboard_to_token_analyzer(self):
        try:
            clip = self.clipboard_get()
        except Exception:
            clip = ""
        self.load_text_to_token_analyzer(clip)

    def load_file_to_token_analyzer(self):
        if self.is_pinned:
            self.attributes("-topmost", False)

        file_path_str = filedialog.askopenfilename(
            title="Выберите файл для подсчёта токенов",
            initialdir=self.project_root,
        )

        if self.is_pinned:
            self.attributes("-topmost", True)

        if not file_path_str:
            return

        file_path = Path(file_path_str)
        try:
            raw_bytes = file_path.read_bytes()
            if b"\x00" in raw_bytes[:4096]:
                messagebox.showwarning(
                    "Бинарный файл",
                    "Выбранный файл является бинарным и не может быть проанализирован как текст.",
                    parent=self,
                )
                return
            text = raw_bytes.decode("utf-8", errors="replace").replace("\r\n", "\n")
        except Exception as e:
            messagebox.showerror("Ошибка чтения", f"Не удалось прочитать файл:\n{e}", parent=self)
            return

        self.load_text_to_token_analyzer(text)
        self.log(f"[ТОКЕНЫ] Загружен файл для анализа: {file_path.name}")

    def clear_token_analyzer(self):
        if getattr(self, "_token_recalc_after_id", None) is not None:
            self.after_cancel(self._token_recalc_after_id)
            self._token_recalc_after_id = None

        self.token_textbox.delete("1.0", "end")
        self.recalculate_tokens()

    def recalculate_tokens(self):
        raw_text = self.token_textbox.get("1.0", "end-1c")
        tokens, cyr_count, _ = estimate_tokens_smart(raw_text)

        chars_total = len(raw_text)
        lines_total = raw_text.count("\n") + 1 if raw_text else 0
        words_total = len(raw_text.split()) if raw_text else 0
        bytes_total = len(raw_text.encode("utf-8", errors="replace"))

        self.metric_labels["tokens"].configure(text=format_number_spaced(tokens))
        self.metric_labels["chars"].configure(text=format_number_spaced(chars_total))
        self.metric_labels["lines"].configure(text=format_number_spaced(lines_total))
        self.metric_labels["words"].configure(text=format_number_spaced(words_total))
        self.metric_labels["size"].configure(text=format_bytes_human(bytes_total))

        if chars_total > 0:
            cyr_pct = int(round((cyr_count / chars_total) * 100))
            self.lang_ratio_label.configure(
                text=f"Кириллица: {cyr_pct}% | Код/Lat: {100 - cyr_pct}%"
            )
        else:
            self.lang_ratio_label.configure(text="Состав: —")

        for capacity, pct_lbl, bar in self.limit_bars:
            ratio = tokens / capacity
            pct_val = ratio * 100
            bar.set(min(1.0, ratio))

            if ratio > 1.0:
                bar.configure(progress_color="#d32f2f")
                pct_lbl.configure(text=f"{pct_val:.1f}% (!)", text_color=("#c62828", "#ef5350"))
            elif ratio > 0.8:
                bar.configure(progress_color="#f57c00")
                pct_lbl.configure(text=f"{pct_val:.1f}%", text_color=("#e65100", "#ffb74d"))
            else:
                bar.configure(progress_color="#1976d2")
                pct_lbl.configure(text=f"{pct_val:.1f}%", text_color=("gray25", "gray85"))
