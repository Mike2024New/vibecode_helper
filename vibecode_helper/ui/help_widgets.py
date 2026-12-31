from typing import Callable
import customtkinter as ctk

from .tooltips import attach_tooltip


def build_help_tab_layout(app):
    """Создаёт UI-разметку вкладки «⁸ 📖 Справочник»."""
    app.tab_help.grid_columnconfigure(0, weight=1)
    app.tab_help.grid_rowconfigure(2, weight=1)

    top_row = ctk.CTkFrame(app.tab_help, fg_color="transparent")
    top_row.grid(row=0, column=0, padx=8, pady=(4, 4), sticky="ew")

    ctk.CTkLabel(
        top_row,
        text="Справочник по возможностям:",
        font=("Arial", 13, "bold"),
    ).pack(side="left")

    app.copy_all_help_btn = ctk.CTkButton(
        top_row,
        text="📋 Скопировать всё для ИИ",
        width=195,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color="#1565C0",
        hover_color="#0D47A1",
        command=app.copy_full_help_for_ai,
    )
    app.copy_all_help_btn.pack(side="right", padx=(6, 0))
    attach_tooltip(
        app.copy_all_help_btn,
        "Скопировать весь справочник в буфер, чтобы вставить в чат ИИ и задать ему вопрос по работе с программой",
    )

    collapse_btn = ctk.CTkButton(
        top_row,
        text="Свернуть все",
        width=96,
        height=30,
        font=("Arial", 11),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.collapse_all_help_sections,
    )
    collapse_btn.pack(side="right", padx=(4, 0))

    expand_btn = ctk.CTkButton(
        top_row,
        text="Раскрыть все",
        width=98,
        height=30,
        font=("Arial", 11),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.expand_all_help_sections,
    )
    expand_btn.pack(side="right")

    search_row = ctk.CTkFrame(app.tab_help, fg_color="transparent")
    search_row.grid(row=1, column=0, padx=8, pady=(0, 6), sticky="ew")
    search_row.grid_columnconfigure(0, weight=1)

    app.help_search_entry = ctk.CTkEntry(
        search_row,
        placeholder_text="🔍 Поиск по справочнику (например: голос, docker, дифф, группа)...",
        height=30,
        font=("Consolas", 12),
    )
    app.help_search_entry.grid(row=0, column=0, padx=(0, 6), sticky="ew")
    app.help_search_entry.bind("<KeyRelease>", app._on_help_search_changed)

    clear_search_btn = ctk.CTkButton(
        search_row,
        text="✕",
        width=30,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.clear_help_search,
    )
    clear_search_btn.grid(row=0, column=1)
    attach_tooltip(clear_search_btn, "Очистить поиск по справочнику")

    app.help_scroll = ctk.CTkScrollableFrame(
        app.tab_help,
        fg_color=("gray88", "#1e1e1e"),
        corner_radius=8,
    )
    app.help_scroll.grid(row=2, column=0, padx=8, pady=(0, 4), sticky="nsew")
    app.help_scroll.grid_columnconfigure(0, weight=1)

    footer_row = ctk.CTkFrame(app.tab_help, fg_color="transparent")
    footer_row.grid(row=3, column=0, padx=8, pady=(0, 4), sticky="ew")

    ctk.CTkLabel(
        footer_row,
        text="ℹ Нажмите на любой раздел, чтобы раскрыть инструкцию, или скопируйте её для ИИ.",
        font=("Arial", 11),
        text_color=("gray40", "gray60"),
    ).pack(side="left")

    app.help_status_label = ctk.CTkLabel(
        footer_row,
        text="",
        font=("Consolas", 12, "bold"),
        text_color=("#2e7d32", "#81c784"),
    )
    app.help_status_label.pack(side="right")


def create_help_section_card(
    parent,
    row_idx: int,
    sec: dict[str, str],
    is_open: bool,
    on_toggle: Callable[[str], None],
    on_copy_section: Callable[[dict[str, str]], None],
    font_family: str = "Consolas",
    font_size: int = 15,
):
    """Отрисовывает одну раскрывающуюся карточку-ветку справочника."""
    sec_id = sec["id"]
    title_font_size = max(13, font_size - 1)
    body_font_size = max(12, font_size - 2)
    card = ctk.CTkFrame(
        parent,
        fg_color=("gray95", "#2b2b2b"),
        corner_radius=8,
        border_width=1,
        border_color=("#64b5f6", "#2c4c6e") if is_open else ("gray75", "#3d3d3d"),
    )
    card.grid(row=row_idx, column=0, padx=4, pady=4, sticky="ew")
    card.grid_columnconfigure(0, weight=1)

    header = ctk.CTkFrame(card, fg_color="transparent")
    header.grid(row=0, column=0, padx=8, pady=5, sticky="ew")
    header.grid_columnconfigure(1, weight=1)

    arrow_lbl = ctk.CTkLabel(
        header,
        text="▾" if is_open else "▸",
        font=("Consolas", 13, "bold"),
        text_color=("#1565C0", "#64b5f6"),
        width=22,
        cursor="hand2",
    )
    arrow_lbl.grid(row=0, column=0, padx=(2, 4))

    title_lbl = ctk.CTkLabel(
        header,
        text=sec["title"],
        font=("Arial", title_font_size, "bold"),
        anchor="w",
        cursor="hand2",
    )
    title_lbl.grid(row=0, column=1, sticky="ew")

    copy_sec_btn = ctk.CTkButton(
        header,
        text="📋",
        width=28,
        height=24,
        font=("Arial", 11),
        fg_color=("gray78", "#3a3a3a"),
        hover_color="#1565C0",
        text_color=("gray10", "white"),
        command=lambda s=sec: on_copy_section(s),
    )
    copy_sec_btn.grid(row=0, column=2, padx=(6, 0))
    attach_tooltip(copy_sec_btn, "Скопировать этот раздел справочника для ИИ")

    for w in (header, arrow_lbl, title_lbl):
        w.bind("<Button-1>", lambda _e, sid=sec_id: on_toggle(sid))

    if is_open:
        body_box = ctk.CTkFrame(
            card,
            fg_color=("gray90", "#22252a"),
            corner_radius=6,
        )
        body_box.grid(row=1, column=0, padx=10, pady=(0, 8), sticky="ew")
        body_box.grid_columnconfigure(0, weight=1)

        body_lbl = ctk.CTkLabel(
            body_box,
            text=sec["body"],
            font=(font_family, body_font_size),
            text_color=("gray15", "gray88"),
            justify="left",
            anchor="w",
            wraplength=680,
        )
        body_lbl.grid(row=0, column=0, padx=10, pady=8, sticky="ew")

        def _sync_body_wrap(event, lbl=body_lbl):
            if lbl.winfo_exists():
                lbl.configure(wraplength=max(260, event.width - 24))

        body_box.bind("<Configure>", _sync_body_wrap, add="+")
