import customtkinter as ctk
from .tooltips import attach_tooltip, format_hotkey_hint


def build_notepad_tab_layout(app):
    """Создаёт все UI-элементы вкладки «📝 Блокнот»."""
    app.tab_notepad.grid_columnconfigure(0, weight=1)
    app.tab_notepad.grid_rowconfigure(1, weight=1)

    # --- Верхняя панель инструментов ---
    top_row = ctk.CTkFrame(app.tab_notepad, fg_color="transparent")
    top_row.grid(row=0, column=0, padx=8, pady=(4, 6), sticky="ew")

    ctk.CTkLabel(
        top_row,
        text="Блокнот:",
        font=("Arial", 13, "bold"),
    ).pack(side="left")

    # Кнопка toggle-записи с микрофона
    app.stt_record_btn = ctk.CTkButton(
        top_row,
        text="🎙",
        width=36,
        height=30,
        font=("Arial", 14, "bold"),
        fg_color="#37474F",
        hover_color="#263238",
        command=app.toggle_stt_recording,
    )
    app.stt_record_btn.pack(side="left", padx=(8, 4))
    attach_tooltip(
        app.stt_record_btn,
        lambda: (
            "Голосовой ввод: клик для старта/стопа\n"
            f"или зажать{format_hotkey_hint(app, 'stt_ptt', 'Ctrl+Space')} в поле текста"
        ),
    )

    # Кнопка выбора модели GigaAM
    app.stt_model_btn = ctk.CTkButton(
        top_row,
        text="🧠",
        width=34,
        height=30,
        font=("Arial", 13),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.open_stt_model_dialog,
    )
    app.stt_model_btn.pack(side="left", padx=(0, 6))
    attach_tooltip(
        app.stt_model_btn,
        lambda: f"Выбор модели распознавания речи (сейчас: {getattr(app, 'stt_model', 'gigaam-v3-e2e-ctc')})",
    )

    clear_btn = ctk.CTkButton(
        top_row,
        text="Очистить",
        width=76,
        height=30,
        font=("Arial", 12),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.clear_notepad,
    )
    clear_btn.pack(side="right", padx=(6, 0))
    attach_tooltip(clear_btn, "Очистить поле блокнота")

    prompts_btn = ctk.CTkButton(
        top_row,
        text="💬 + Промпты",
        width=112,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color="#4527A0",
        hover_color="#311B92",
        command=app.append_prompts_to_notepad,
    )
    prompts_btn.pack(side="right", padx=(6, 0))
    attach_tooltip(prompts_btn, "Добавить активные мини-промпты в конец текста")

    open_file_btn = ctk.CTkButton(
        top_row,
        text="📂 Открыть файл",
        width=122,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color="#2e7d32",
        hover_color="#1b5e20",
        command=app.open_file_in_notepad,
    )
    open_file_btn.pack(side="right", padx=(6, 0))
    attach_tooltip(open_file_btn, "Открыть текстовый файл проекта в блокноте")

    paste_btn = ctk.CTkButton(
        top_row,
        text="📋 Из буфера",
        width=110,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color="#37474F",
        hover_color="#263238",
        command=app.paste_clipboard_to_notepad,
    )
    paste_btn.pack(side="right")
    attach_tooltip(paste_btn, "Добавить текст из буфера обмена")

    # --- Центральное поле редактора ---
    app.notepad_textbox = ctk.CTkTextbox(
        app.tab_notepad,
        font=(app.font_family, app.font_size),
        wrap="word",
        corner_radius=8,
    )
    app.notepad_textbox.grid(row=1, column=0, padx=8, pady=(0, 6), sticky="nsew")
    app.notepad_textbox.bind("<KeyRelease>", app._on_notepad_key_release)

    # --- Нижняя панель: живая аналитика + кнопки копирования ---
    bottom_bar = ctk.CTkFrame(
        app.tab_notepad,
        fg_color=("gray86", "#20262e"),
        corner_radius=8,
        border_width=1,
        border_color=("gray75", "#2f3b4a"),
    )
    bottom_bar.grid(row=2, column=0, padx=8, pady=(0, 6), sticky="ew")
    bottom_bar.grid_columnconfigure(0, weight=1)

    info_col = ctk.CTkFrame(bottom_bar, fg_color="transparent")
    info_col.grid(row=0, column=0, padx=10, pady=6, sticky="ew")

    app.notepad_stats_label = ctk.CTkLabel(
        info_col,
        text="≈ 0 ток. | 0 симв. | 0 стр. | 0 слов | 0 Б",
        font=("Consolas", 12, "bold"),
        text_color=("#1565C0", "#64b5f6"),
        anchor="w",
    )
    app.notepad_stats_label.pack(anchor="w")

    app.notepad_status_label = ctk.CTkLabel(
        info_col,
        text="Введите текст или нажмите 🎙 для голосового ввода",
        font=("Consolas", 11),
        text_color=("gray40", "gray65"),
        anchor="w",
    )
    app.notepad_status_label.pack(anchor="w")

    btns_col = ctk.CTkFrame(bottom_bar, fg_color="transparent")
    btns_col.grid(row=0, column=1, padx=10, pady=6, sticky="e")

    app.notepad_copy_text_btn = ctk.CTkButton(
        btns_col,
        text="📋 Текст",
        width=105,
        height=34,
        font=("Arial", 12, "bold"),
        fg_color="#1565C0",
        hover_color="#0D47A1",
        command=lambda: app.copy_notepad_content(as_file=False),
    )
    app.notepad_copy_text_btn.pack(side="left", padx=(0, 6))
    attach_tooltip(app.notepad_copy_text_btn, "Скопировать содержимое блокнота как обычный текст")

    app.notepad_copy_file_btn = ctk.CTkButton(
        btns_col,
        text="📄 Файл",
        width=105,
        height=34,
        font=("Arial", 12, "bold"),
        fg_color="#00695C",
        hover_color="#004D40",
        command=lambda: app.copy_notepad_content(as_file=True),
    )
    app.notepad_copy_file_btn.pack(side="left")
    attach_tooltip(app.notepad_copy_file_btn, "Упаковать текст во временный .txt и положить в буфер как файл")
