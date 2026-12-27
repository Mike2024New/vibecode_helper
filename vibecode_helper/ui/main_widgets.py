import customtkinter as ctk
from .tooltips import attach_tooltip, format_hotkey_hint
from .ui_theme import NEUTRAL_ICON_BTN_STYLE


def build_main_tab_layout(app):
    """Создаёт все UI-элементы вкладки «Главная»."""
    app.tab_main.grid_columnconfigure(0, weight=1)
    app.tab_main.grid_rowconfigure(2, weight=1)

    # --- Верхняя строка: Корень + Копировать + Пакет + Авто-ловушка + Мини + Поверх ---
    top_frame = ctk.CTkFrame(app.tab_main, fg_color="transparent")
    top_frame.grid(row=0, column=0, padx=8, pady=(4, 4), sticky="ew")

    app.root_label = ctk.CTkLabel(
        top_frame,
        text=f"Корень: {app.get_root_display_text()}",
        text_color=("#2e7d32", "#81c784"),
        font=(app.font_family, 13, "bold"),
    )
    app.root_label.pack(side="left")

    app.copy_root_btn = ctk.CTkButton(
        top_frame,
        text="📋",
        width=28,
        height=26,
        font=("Arial", 13),
        command=app.copy_project_root,
        **NEUTRAL_ICON_BTN_STYLE,
    )
    app.copy_root_btn.pack(side="left", padx=(8, 0))
    attach_tooltip(app.copy_root_btn, "Скопировать путь корня проекта в буфер")

    right_controls = [
        (
            "pin_btn",
            "📌",
            app.toggle_pin,
            0,
            lambda: f"Закрепить окно поверх остальных окон{format_hotkey_hint(app, 'toggle_pin', 'Ctrl+T')}",
        ),
        (
            "compact_btn",
            "🗕",
            app.toggle_compact_mode,
            6,
            lambda: f"Свернуть в компактный мини-режим{format_hotkey_hint(app, 'toggle_compact', 'Ctrl+M')}",
        ),
        (
            "auto_watch_btn",
            "⚡",
            app.toggle_auto_watch,
            6,
            lambda: f"Авто-ловушка буфера обмена{format_hotkey_hint(app, 'toggle_auto_watch', 'Ctrl+E')}",
        ),
        (
            "batch_mode_btn",
            "📦",
            app.toggle_batch_mode,
            6,
            lambda: f"Пакетный режим мульти-вставки файлов{format_hotkey_hint(app, 'toggle_batch', 'Ctrl+B')}",
        ),
    ]
    for attr_name, icon_text, callback, pad_right, tip_provider in right_controls:
        btn = ctk.CTkButton(
            top_frame,
            text=icon_text,
            width=34,
            height=30,
            font=("Arial", 14),
            command=callback,
            **NEUTRAL_ICON_BTN_STYLE,
        )
        btn.pack(side="right", padx=(0, pad_right))
        setattr(app, attr_name, btn)
        attach_tooltip(btn, tip_provider)

    app.entry_hint_label = ctk.CTkLabel(
        top_frame,
        text="",
        text_color=("#d84315", "#ffb74d"),
        font=("Consolas", 12, "bold"),
    )
    app.entry_hint_label.pack(side="right", padx=10)

    # --- Средняя строка: Поле пути + Вставить + Удалить ---
    mid_frame = ctk.CTkFrame(app.tab_main, fg_color="transparent")
    mid_frame.grid(row=1, column=0, padx=8, pady=6, sticky="ew")
    mid_frame.grid_columnconfigure(0, weight=1)

    app.path_entry = ctk.CTkEntry(
        mid_frame,
        placeholder_text="Кликни сюда — путь подставится сам...",
        height=42,
        font=(app.font_family, app.font_size),
    )
    app.path_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")
    app.path_entry.bind("<Button-1>", app.on_entry_click)
    app.path_entry.bind("<Return>", lambda _event: app.paste_code_to_file())

    app.main_paste_btn = ctk.CTkButton(
        mid_frame,
        text="Вставить",
        width=105,
        height=42,
        font=("Arial", 14, "bold"),
        fg_color="#1F6AA5",
        hover_color="#144870",
        command=app.paste_code_to_file,
    )
    app.main_paste_btn.grid(row=0, column=1, padx=(0, 8))
    attach_tooltip(app.main_paste_btn, "Записать код из буфера обмена в проект (Enter)")

    del_btn = ctk.CTkButton(
        mid_frame,
        text="Удалить",
        width=95,
        height=42,
        font=("Arial", 14, "bold"),
        fg_color="#b71c1c",
        hover_color="#7f0000",
        command=app.delete_target_file,
    )
    del_btn.grid(row=0, column=2)
    attach_tooltip(del_btn, "Удалить указанный файл (с возможностью отката в истории)")

    # --- Нижняя панель: Слева История (откат), Справа Инфо-лог ---
    bottom_split = ctk.CTkFrame(app.tab_main, fg_color="transparent")
    bottom_split.grid(row=2, column=0, padx=8, pady=(4, 6), sticky="nsew")
    bottom_split.grid_columnconfigure(0, weight=1)
    bottom_split.grid_columnconfigure(1, weight=1)
    bottom_split.grid_rowconfigure(1, weight=1)

    hist_header_row = ctk.CTkFrame(bottom_split, fg_color="transparent")
    hist_header_row.grid(row=0, column=0, padx=(2, 5), pady=(0, 3), sticky="ew")

    app.history_header_label = ctk.CTkLabel(
        hist_header_row,
        text=f"История изменений (до {app.history_limit}):",
        font=("Arial", 12, "bold"),
        text_color=("gray25", "gray80"),
    )
    app.history_header_label.pack(side="left")

    clear_hist_btn = ctk.CTkButton(
        hist_header_row,
        text="🧹",
        width=26,
        height=22,
        font=("Arial", 12),
        command=app.clear_history_list,
        **NEUTRAL_ICON_BTN_STYLE,
    )
    clear_hist_btn.pack(side="right")
    attach_tooltip(clear_hist_btn, "Очистить список истории изменений")

    log_header_row = ctk.CTkFrame(bottom_split, fg_color="transparent")
    log_header_row.grid(row=0, column=1, padx=(5, 2), pady=(0, 3), sticky="ew")

    ctk.CTkLabel(
        log_header_row,
        text="Инфо-лог:",
        font=("Arial", 12, "bold"),
        text_color=("gray25", "gray80"),
    ).pack(side="left")

    clear_log_btn = ctk.CTkButton(
        log_header_row,
        text="🧹",
        width=26,
        height=22,
        font=("Arial", 12),
        command=app.clear_info_log,
        **NEUTRAL_ICON_BTN_STYLE,
    )
    clear_log_btn.pack(side="right")
    attach_tooltip(clear_log_btn, "Очистить окно инфо-лога")

    app.history_scroll = ctk.CTkScrollableFrame(
        bottom_split,
        fg_color=("gray88", "#1e1e1e"),
        corner_radius=6,
    )
    app.history_scroll.grid(row=1, column=0, padx=(0, 5), sticky="nsew")
    app.history_scroll.grid_columnconfigure(0, weight=1)

    app.log_box = ctk.CTkTextbox(
        bottom_split,
        font=(app.font_family, max(11, app.font_size - 2)),
        state="disabled",
        corner_radius=6,
    )
    app.log_box.grid(row=1, column=1, padx=(5, 0), sticky="nsew")
