import customtkinter as ctk


def build_specific_files_dialog_ui(dialog):
    """Создаёт UI-разметку модального окна точечного выбора файлов."""
    dialog.grid_columnconfigure(0, weight=1)
    dialog.grid_rowconfigure(2, weight=1)

    top_row = ctk.CTkFrame(dialog, fg_color="transparent")
    top_row.grid(row=0, column=0, padx=16, pady=(12, 4), sticky="ew")

    ctk.CTkLabel(
        top_row,
        text="Вставьте ответ ИИ или список файлов:",
        font=("Arial", 13, "bold"),
    ).pack(side="left")

    ctk.CTkButton(
        top_row,
        text="Очистить",
        width=76,
        height=28,
        font=("Arial", 11),
        fg_color=("gray75", "#3a3a3a"),
        hover_color=("gray65", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=dialog.clear_text,
    ).pack(side="right", padx=(6, 0))

    ctk.CTkButton(
        top_row,
        text="📋 Вставить из буфера",
        width=145,
        height=28,
        font=("Arial", 11, "bold"),
        fg_color="#37474F",
        hover_color="#263238",
        command=dialog.paste_from_clipboard,
    ).pack(side="right")

    ctk.CTkLabel(
        dialog,
        text="Например: «мне не хватает файлов tests/test_file_ops.py и main.py» — утилита сама найдёт существующие пути.",
        font=("Arial", 11),
        text_color=("gray35", "gray70"),
        wraplength=520,
        justify="left",
        anchor="w",
    ).grid(row=1, column=0, padx=16, pady=(0, 6), sticky="ew")

    dialog.input_box = ctk.CTkTextbox(
        dialog,
        font=("Consolas", 12),
        wrap="word",
        corner_radius=8,
    )
    dialog.input_box.grid(row=2, column=0, padx=16, pady=(0, 8), sticky="nsew")
    dialog.input_box.bind("<KeyRelease>", dialog._on_input_changed)

    preview_card = ctk.CTkFrame(
        dialog,
        fg_color=("gray88", "#20262e"),
        corner_radius=6,
        border_width=1,
        border_color=("gray75", "#2f3b4a"),
    )
    preview_card.grid(row=3, column=0, padx=16, pady=(0, 10), sticky="ew")
    preview_card.grid_columnconfigure(0, weight=1)

    dialog.summary_label = ctk.CTkLabel(
        preview_card,
        text="Ожидание текста... (найдено файлов: 0)",
        font=("Consolas", 12, "bold"),
        text_color=("gray40", "gray65"),
        anchor="w",
    )
    dialog.summary_label.grid(row=0, column=0, padx=10, pady=(6, 2), sticky="ew")

    dialog.files_preview_label = ctk.CTkLabel(
        preview_card,
        text="—",
        font=("Consolas", 11),
        text_color=("gray30", "gray75"),
        wraplength=510,
        justify="left",
        anchor="w",
    )
    dialog.files_preview_label.grid(row=1, column=0, padx=10, pady=(0, 6), sticky="ew")

    btn_row = ctk.CTkFrame(dialog, fg_color="transparent")
    btn_row.grid(row=4, column=0, padx=16, pady=(0, 14), sticky="ew")

    dialog.copy_text_btn = ctk.CTkButton(
        btn_row,
        text="📋 Копировать текст",
        width=165,
        height=34,
        font=("Arial", 12, "bold"),
        fg_color="#1565C0",
        hover_color="#0D47A1",
        command=lambda: dialog.copy_detected_files(as_file=False),
    )
    dialog.copy_text_btn.pack(side="left", padx=(0, 8))

    dialog.copy_file_btn = ctk.CTkButton(
        btn_row,
        text="📄 Копировать как файл",
        width=175,
        height=34,
        font=("Arial", 12, "bold"),
        fg_color="#00695C",
        hover_color="#004D40",
        command=lambda: dialog.copy_detected_files(as_file=True),
    )
    dialog.copy_file_btn.pack(side="left")

    ctk.CTkButton(
        btn_row,
        text="Закрыть",
        width=95,
        height=34,
        font=("Arial", 12),
        fg_color=("gray75", "#3a3a3a"),
        hover_color=("gray65", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=dialog.destroy,
    ).pack(side="right")
