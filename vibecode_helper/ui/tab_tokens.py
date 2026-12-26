import re
from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk


class TokensTabMixin:
    """Логика и интерфейс вкладки «📊 Токены» (анализатор буфера обмена, файлов и текста)."""

    def build_tokens_tab(self):
        self.tab_tokens.grid_columnconfigure(0, weight=1)
        self.tab_tokens.grid_rowconfigure(2, weight=1)

        # --- Верхняя панель: заголовок и кнопки управления ---
        top_row = ctk.CTkFrame(self.tab_tokens, fg_color="transparent")
        top_row.grid(row=0, column=0, padx=8, pady=(4, 6), sticky="ew")

        ctk.CTkLabel(
            top_row,
            text="Анализатор текста и токенов:",
            font=("Arial", 13, "bold"),
        ).pack(side="left")

        ctk.CTkButton(
            top_row,
            text="Очистить",
            width=80,
            height=30,
            font=("Arial", 12),
            fg_color=("gray78", "#3a3a3a"),
            hover_color=("gray68", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.clear_token_analyzer,
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            top_row,
            text="📂 Открыть файл",
            width=130,
            height=30,
            font=("Arial", 12, "bold"),
            fg_color="#2e7d32",
            hover_color="#1b5e20",
            command=self.load_file_to_token_analyzer,
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            top_row,
            text="📋 Взять из буфера",
            width=150,
            height=30,
            font=("Arial", 12, "bold"),
            fg_color="#1565C0",
            hover_color="#0D47A1",
            command=self.load_clipboard_to_token_analyzer,
        ).pack(side="right")

        # --- Панель карточек с метриками ---
        stats_frame = ctk.CTkFrame(
            self.tab_tokens, fg_color=("gray88", "#242424"), corner_radius=8
        )
        stats_frame.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="ew")
        stats_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        self.metric_labels: dict[str, ctk.CTkLabel] = {}
        metrics_def = [
            ("tokens", "≈ Токенов", "0", ("#1565C0", "#64b5f6")),
            ("chars", "Символов", "0", ("#2e7d32", "#81c784")),
            ("lines", "Строк", "0", ("gray20", "gray90")),
            ("words", "Слов", "0", ("gray20", "gray90")),
            ("size", "Размер", "0 Б", ("#e65100", "#ffb74d")),
        ]

        for col_idx, (key, title, default_val, val_color) in enumerate(metrics_def):
            box = ctk.CTkFrame(
                stats_frame, fg_color=("gray95", "#2d2d2d"), corner_radius=6
            )
            box.grid(row=0, column=col_idx, padx=5, pady=8, sticky="ew")

            ctk.CTkLabel(
                box,
                text=title,
                font=("Arial", 11),
                text_color=("gray40", "gray65"),
            ).pack(pady=(5, 0))

            val_lbl = ctk.CTkLabel(
                box,
                text=default_val,
                font=("Consolas", 15, "bold"),
                text_color=val_color,
            )
            val_lbl.pack(pady=(0, 6))
            self.metric_labels[key] = val_lbl

        # --- Основная рабочая область: Слева текст, Справа заполнение контекстных окон ---
        body_split = ctk.CTkFrame(self.tab_tokens, fg_color="transparent")
        body_split.grid(row=2, column=0, padx=8, pady=(0, 6), sticky="nsew")
        body_split.grid_columnconfigure(0, weight=3)
        body_split.grid_columnconfigure(1, weight=2)
        body_split.grid_rowconfigure(0, weight=1)

        # Левая колонка: текстовое поле для просмотра / редактирования
        self.token_textbox = ctk.CTkTextbox(
            body_split,
            font=(self.font_family, max(11, self.font_size - 2)),
            corner_radius=6,
        )
        self.token_textbox.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        self.token_textbox.bind("<KeyRelease>", lambda _e: self.recalculate_tokens())

        # Правая колонка: сводка по составу текста и лимитам LLM
        limits_card = ctk.CTkFrame(
            body_split, fg_color=("gray88", "#242424"), corner_radius=8
        )
        limits_card.grid(row=0, column=1, padx=(6, 0), sticky="nsew")
        limits_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            limits_card,
            text="Заполнение окна контекста LLM:",
            font=("Arial", 12, "bold"),
        ).grid(row=0, column=0, padx=12, pady=(8, 4), sticky="w")

        self.limit_bars: list[tuple[int, ctk.CTkLabel, ctk.CTkProgressBar]] = []
        windows = [
            ("8K (базовый чат)", 8_192),
            ("32K (средний контекст)", 32_768),
            ("128K (GPT-4o / стандарт)", 128_000),
            ("200K (Claude Sonnet/Opus)", 200_000),
            ("1M (Gemini Pro/Flash)", 1_000_000),
        ]

        for idx, (label_text, capacity) in enumerate(windows, start=1):
            row_f = ctk.CTkFrame(limits_card, fg_color="transparent")
            row_f.grid(row=idx, column=0, padx=12, pady=2, sticky="ew")
            row_f.grid_columnconfigure(0, weight=1)

            top_lbl_row = ctk.CTkFrame(row_f, fg_color="transparent")
            top_lbl_row.grid(row=0, column=0, sticky="ew")

            ctk.CTkLabel(
                top_lbl_row,
                text=label_text,
                font=("Arial", 11),
                text_color=("gray30", "gray75"),
            ).pack(side="left")

            pct_lbl = ctk.CTkLabel(
                top_lbl_row,
                text="0.0%",
                font=("Consolas", 11, "bold"),
            )
            pct_lbl.pack(side="right")

            bar = ctk.CTkProgressBar(row_f, height=6)
            bar.set(0)
            bar.grid(row=1, column=0, pady=(2, 1), sticky="ew")

            self.limit_bars.append((capacity, pct_lbl, bar))

        # Соотношение кириллицы / латиницы
        self.lang_ratio_label = ctk.CTkLabel(
            limits_card,
            text="Состав: —",
            font=("Consolas", 11),
            text_color=("gray35", "gray70"),
            anchor="w",
        )
        self.lang_ratio_label.grid(
            row=len(windows) + 1, column=0, padx=12, pady=(4, 2), sticky="ew"
        )

        # Дисклеймер о погрешности расчёта
        ctk.CTkLabel(
            limits_card,
            text="ℹ Ориентировочная оценка (±10–15% в зависимости от токенизатора LLM).",
            font=("Arial", 10),
            text_color=("gray45", "gray55"),
            wraplength=260,
            justify="left",
            anchor="w",
        ).grid(row=len(windows) + 2, column=0, padx=12, pady=(0, 6), sticky="ew")

    def estimate_tokens_smart(self, text: str) -> tuple[int, int, int]:
        if not text:
            return 0, 0, 0

        cyrillic_chars = len(re.findall(r"[а-яА-ЯёЁ]", text))
        other_chars = len(text) - cyrillic_chars

        tokens = int(round((cyrillic_chars / 2.1) + (other_chars / 3.8)))
        return max(1, tokens), cyrillic_chars, other_chars

    def format_bytes_human(self, num_bytes: int) -> str:
        if num_bytes < 1024:
            return f"{num_bytes} Б"
        if num_bytes < 1024 * 1024:
            return f"{num_bytes / 1024:.1f} КБ"
        return f"{num_bytes / (1024 * 1024):.2f} МБ"

    def load_clipboard_to_token_analyzer(self):
        try:
            clip = self.clipboard_get()
        except Exception:
            clip = ""

        self.token_textbox.delete("1.0", "end")
        if clip:
            self.token_textbox.insert("1.0", clip)
        self.recalculate_tokens()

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

        self.token_textbox.delete("1.0", "end")
        self.token_textbox.insert("1.0", text)
        self.recalculate_tokens()
        self.log(f"[ТОКЕНЫ] Загружен файл для анализа: {file_path.name}")

    def clear_token_analyzer(self):
        self.token_textbox.delete("1.0", "end")
        self.recalculate_tokens()

    def recalculate_tokens(self):
        raw_text = self.token_textbox.get("1.0", "end-1c")
        tokens, cyr_count, other_count = self.estimate_tokens_smart(raw_text)

        chars_total = len(raw_text)
        lines_total = len(raw_text.splitlines()) if raw_text else 0
        words_total = len(raw_text.split()) if raw_text else 0
        bytes_total = len(raw_text.encode("utf-8", errors="replace"))

        self.metric_labels["tokens"].configure(text=f"{tokens:,}".replace(",", " "))
        self.metric_labels["chars"].configure(text=f"{chars_total:,}".replace(",", " "))
        self.metric_labels["lines"].configure(text=f"{lines_total:,}".replace(",", " "))
        self.metric_labels["words"].configure(text=f"{words_total:,}".replace(",", " "))
        self.metric_labels["size"].configure(text=self.format_bytes_human(bytes_total))

        if chars_total > 0:
            cyr_pct = int(round((cyr_count / chars_total) * 100))
            code_pct = 100 - cyr_pct
            self.lang_ratio_label.configure(
                text=f"Кириллица: {cyr_pct}% | Код/Lat: {code_pct}%"
            )
        else:
            self.lang_ratio_label.configure(text="Состав: —")

        for capacity, pct_lbl, bar in self.limit_bars:
            ratio = tokens / capacity
            pct_val = ratio * 100
            bar.set(min(1.0, ratio))

            if ratio > 1.0:
                bar.configure(progress_color="#d32f2f")
                pct_lbl.configure(
                    text=f"{pct_val:.1f}% (!)", text_color=("#c62828", "#ef5350")
                )
            elif ratio > 0.8:
                bar.configure(progress_color="#f57c00")
                pct_lbl.configure(
                    text=f"{pct_val:.1f}%", text_color=("#e65100", "#ffb74d")
                )
            else:
                bar.configure(progress_color="#1976d2")
                pct_lbl.configure(
                    text=f"{pct_val:.1f}%", text_color=("gray25", "gray85")
                )
