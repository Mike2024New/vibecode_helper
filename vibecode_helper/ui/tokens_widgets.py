import customtkinter as ctk


def build_metrics_panel(parent) -> dict[str, ctk.CTkLabel]:
    """Создаёт верхнюю панель с карточками метрик (токены, символы, строки, слова, размер)."""
    stats_frame = ctk.CTkFrame(
        parent, fg_color=("gray88", "#242424"), corner_radius=8
    )
    stats_frame.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="ew")
    stats_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

    metric_labels: dict[str, ctk.CTkLabel] = {}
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
        metric_labels[key] = val_lbl

    return metric_labels


def build_limits_panel(
    parent,
) -> tuple[list[tuple[int, ctk.CTkLabel, ctk.CTkProgressBar]], ctk.CTkLabel]:
    """Создаёт правую панель с прогресс-барами заполнения окон LLM."""
    limits_card = ctk.CTkFrame(
        parent, fg_color=("gray88", "#242424"), corner_radius=8
    )
    limits_card.grid(row=0, column=1, padx=(6, 0), sticky="nsew")
    limits_card.grid_columnconfigure(0, weight=1)

    ctk.CTkLabel(
        limits_card,
        text="Заполнение окна контекста LLM:",
        font=("Arial", 12, "bold"),
    ).grid(row=0, column=0, padx=12, pady=(8, 4), sticky="w")

    limit_bars: list[tuple[int, ctk.CTkLabel, ctk.CTkProgressBar]] = []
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

        limit_bars.append((capacity, pct_lbl, bar))

    lang_ratio_label = ctk.CTkLabel(
        limits_card,
        text="Состав: —",
        font=("Consolas", 11),
        text_color=("gray35", "gray70"),
        anchor="w",
    )
    lang_ratio_label.grid(
        row=len(windows) + 1, column=0, padx=12, pady=(4, 2), sticky="ew"
    )

    ctk.CTkLabel(
        limits_card,
        text="ℹ Ориентировочная оценка (±10–15% в зависимости от токенизатора LLM).",
        font=("Arial", 10),
        text_color=("gray45", "gray55"),
        wraplength=260,
        justify="left",
        anchor="w",
    ).grid(row=len(windows) + 2, column=0, padx=12, pady=(0, 6), sticky="ew")

    return limit_bars, lang_ratio_label
