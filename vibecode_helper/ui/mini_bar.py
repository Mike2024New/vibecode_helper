import customtkinter as ctk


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

    app.mini_batch_btn = ctk.CTkButton(
        top_row,
        text="📦",
        width=30,
        height=28,
        font=("Arial", 13),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.toggle_batch_mode,
    )
    app.mini_batch_btn.grid(row=0, column=1, padx=(0, 4))

    app.mini_auto_watch_btn = ctk.CTkButton(
        top_row,
        text="⚡",
        width=30,
        height=28,
        font=("Arial", 13),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.toggle_auto_watch,
    )
    app.mini_auto_watch_btn.grid(row=0, column=2, padx=(0, 4))

    app.mini_expand_btn = ctk.CTkButton(
        top_row,
        text="🗖",
        width=30,
        height=28,
        font=("Arial", 13),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.toggle_compact_mode,
    )
    app.mini_expand_btn.grid(row=0, column=3, padx=(0, 4))

    app.mini_pin_btn = ctk.CTkButton(
        top_row,
        text="📌",
        width=30,
        height=28,
        font=("Arial", 13),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.toggle_pin,
    )
    app.mini_pin_btn.grid(row=0, column=4)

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
