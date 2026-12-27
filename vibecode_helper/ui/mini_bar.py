import customtkinter as ctk
from .ui_theme import NEUTRAL_ICON_BTN_STYLE


def build_mini_mode_frame(app) -> ctk.CTkFrame:
    """Создаёт компактную панель мини-режима (статус + пакет/авто-ловушка/развернуть/поверх + Вставить)."""
    frame = ctk.CTkFrame(app, corner_radius=8)
    frame.grid_columnconfigure(0, weight=1)
    frame.grid_rowconfigure(1, weight=1)

    top_row = ctk.CTkFrame(frame, fg_color="transparent")
    top_row.grid(row=0, column=0, padx=10, pady=(8, 4), sticky="ew")
    top_row.grid_columnconfigure(0, weight=1)

    app.mini_status_label = ctk.CTkLabel(
        top_row,
        text="Готов к вставке по маркеру",
        font=("Consolas", 11, "bold"),
        text_color=("#2e7d32", "#81c784"),
        anchor="w",
    )
    app.mini_status_label.grid(row=0, column=0, padx=(0, 6), sticky="ew")

    mini_buttons = [
        ("mini_batch_btn", "📦", app.toggle_batch_mode),
        ("mini_auto_watch_btn", "⚡", app.toggle_auto_watch),
        ("mini_expand_btn", "🗖", app.toggle_compact_mode),
        ("mini_pin_btn", "📌", app.toggle_pin),
    ]
    for col_idx, (attr_name, icon_text, callback) in enumerate(mini_buttons, start=1):
        pad_right = 0 if col_idx == len(mini_buttons) else 4
        btn = ctk.CTkButton(
            top_row,
            text=icon_text,
            width=30,
            height=28,
            font=("Arial", 13),
            command=callback,
            **NEUTRAL_ICON_BTN_STYLE,
        )
        btn.grid(row=0, column=col_idx, padx=(0, pad_right))
        setattr(app, attr_name, btn)

    app.mini_paste_btn = ctk.CTkButton(
        frame,
        text="Вставить",
        height=44,
        font=("Arial", 15, "bold"),
        fg_color="#1F6AA5",
        hover_color="#144870",
        command=app.paste_code_to_file,
    )
    app.mini_paste_btn.grid(row=1, column=0, padx=10, pady=(2, 10), sticky="nsew")

    return frame
