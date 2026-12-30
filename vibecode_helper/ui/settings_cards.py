import customtkinter as ctk
from ..config import DEFAULT_CORRUPT_MARKERS, DEFAULT_TAG_PREFIX
from .color_themes import THEME_CHOICES, THEME_ID_TO_LABEL
from .hotkeys_dialog import DEFAULT_HOTKEYS


SETTINGS_CARD_BG = ("gray86", "#2b2b2b")
SETTINGS_CARD_FG = ("gray92", "#242424")


def build_root_dir_card(parent, app, row: int):
    card = ctk.CTkFrame(
        parent, fg_color=SETTINGS_CARD_FG, bg_color=SETTINGS_CARD_BG, corner_radius=8
    )
    card.grid(row=row, column=0, padx=6, pady=(4, 5), sticky="ew")

    ctk.CTkLabel(
        card,
        text="Рабочая директория (только на текущую сессию):",
        font=("Arial", 13, "bold"),
    ).pack(anchor="w", padx=14, pady=(6, 3))

    dir_row = ctk.CTkFrame(card, fg_color="transparent")
    dir_row.pack(fill="x", padx=14, pady=(2, 8))

    ctk.CTkButton(
        dir_row,
        text="📁 Выбрать папку",
        width=150,
        height=30,
        font=("Arial", 13),
        command=app.select_project_root,
    ).pack(side="left")

    app.settings_root_label = ctk.CTkLabel(
        dir_row,
        text=app.project_root,
        text_color=("gray30", "gray75"),
        font=("Consolas", 12),
    )
    app.settings_root_label.pack(side="left", padx=12)


def build_hotkeys_card(parent, app, row: int):
    card = ctk.CTkFrame(
        parent, fg_color=SETTINGS_CARD_FG, bg_color=SETTINGS_CARD_BG, corner_radius=8
    )
    card.grid(row=row, column=0, padx=6, pady=5, sticky="ew")

    hk_row = ctk.CTkFrame(card, fg_color="transparent")
    hk_row.pack(fill="x", padx=14, pady=8)

    ctk.CTkLabel(
        hk_row, text="Горячие клавиши:", font=("Arial", 13, "bold")
    ).pack(side="left", padx=(0, 12))

    ctk.CTkButton(
        hk_row,
        text="⌨ Настроить клавиши",
        width=185,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color="#37474F",
        hover_color="#263238",
        command=app.open_hotkeys_dialog,
    ).pack(side="left")

    hk = getattr(app, "hotkeys", DEFAULT_HOTKEYS)
    summary_text = (
        f"🎙 {hk.get('stt_ptt', 'Ctrl+Space')} | "
        f"🗕 {hk.get('toggle_compact', 'Ctrl+M')} | "
        f"📦 {hk.get('toggle_batch', 'Ctrl+B')} | "
        f"⚡ {hk.get('toggle_auto_watch', 'Ctrl+E')} | "
        f"📌 {hk.get('toggle_pin', 'Ctrl+T')}"
    )
    app.hotkeys_summary_label = ctk.CTkLabel(
        hk_row,
        text=summary_text,
        font=("Consolas", 11, "bold"),
        text_color=("#1565C0", "#64b5f6"),
    )
    app.hotkeys_summary_label.pack(side="left", padx=12)


def build_behavior_card(parent, app, row: int):
    card = ctk.CTkFrame(
        parent, fg_color=SETTINGS_CARD_FG, bg_color=SETTINGS_CARD_BG, corner_radius=8
    )
    card.grid(row=row, column=0, padx=6, pady=5, sticky="ew")

    theme_row = ctk.CTkFrame(card, fg_color="transparent")
    theme_row.pack(fill="x", padx=14, pady=(8, 4))

    ctk.CTkLabel(
        theme_row, text="Тема интерфейса:", font=("Arial", 13, "bold")
    ).pack(side="left", padx=(0, 12))

    app.theme_switch = ctk.CTkSegmentedButton(
        theme_row,
        values=THEME_CHOICES,
        width=495,
        height=28,
        font=("Arial", 11, "bold"),
        command=app.change_theme,
    )
    app.theme_switch.set(THEME_ID_TO_LABEL.get(app.appearance_mode, "🌙 Тёмная"))
    app.theme_switch.pack(side="left")

    hist_row = ctk.CTkFrame(card, fg_color="transparent")
    hist_row.pack(fill="x", padx=14, pady=(4, 4))

    ctk.CTkLabel(
        hist_row, text="Глубина истории (откат):", font=("Arial", 13, "bold")
    ).pack(side="left", padx=(0, 12))

    app.history_slider = ctk.CTkSlider(
        hist_row,
        from_=3,
        to=50,
        number_of_steps=47,
        width=190,
        command=app.change_history_limit,
    )
    app.history_slider.set(app.history_limit)
    app.history_slider.pack(side="left", padx=(0, 10))

    app.history_limit_label = ctk.CTkLabel(
        hist_row,
        text=f"{app.history_limit} действ.",
        font=("Arial", 13, "bold"),
    )
    app.history_limit_label.pack(side="left")

    marker_row = ctk.CTkFrame(card, fg_color="transparent")
    marker_row.pack(fill="x", padx=14, pady=(4, 8))

    ctk.CTkLabel(
        marker_row,
        text="Поиск маркера пути в коде (первых строк):",
        font=("Arial", 13, "bold"),
    ).pack(side="left", padx=(0, 12))

    app.marker_lines_slider = ctk.CTkSlider(
        marker_row,
        from_=1,
        to=50,
        number_of_steps=49,
        width=160,
        command=app.change_marker_search_lines,
    )
    app.marker_lines_slider.set(app.marker_search_lines)
    app.marker_lines_slider.pack(side="left", padx=(0, 10))

    app.marker_lines_label = ctk.CTkLabel(
        marker_row,
        text=f"{app.marker_search_lines} стр.",
        font=("Arial", 13, "bold"),
    )
    app.marker_lines_label.pack(side="left")

    toast_row = ctk.CTkFrame(card, fg_color="transparent")
    toast_row.pack(fill="x", padx=14, pady=(2, 8))

    toast_enabled = bool(getattr(app, "cursor_toast_enabled", True))
    toast_sec = int(round(float(getattr(app, "cursor_toast_seconds", 4.0))))

    app.cursor_toast_var = ctk.BooleanVar(value=toast_enabled)
    app.cursor_toast_switch = ctk.CTkSwitch(
        toast_row,
        text="🔔 Алерт у курсора при вставке:",
        variable=app.cursor_toast_var,
        font=("Arial", 12, "bold"),
        command=app.toggle_cursor_toast_setting,
    )
    app.cursor_toast_switch.pack(side="left", padx=(0, 12))

    app.cursor_toast_slider = ctk.CTkSlider(
        toast_row,
        from_=1,
        to=15,
        number_of_steps=14,
        width=130,
        state="normal" if toast_enabled else "disabled",
        command=app.change_cursor_toast_seconds,
    )
    app.cursor_toast_slider.set(toast_sec)
    app.cursor_toast_slider.pack(side="left", padx=(0, 8))

    app.cursor_toast_sec_label = ctk.CTkLabel(
        toast_row,
        text=f"{toast_sec} сек.",
        font=("Arial", 12, "bold"),
        text_color=("gray20", "gray85") if toast_enabled else ("gray50", "gray50"),
    )
    app.cursor_toast_sec_label.pack(side="left")


def build_font_card(parent, app, row: int):
    card = ctk.CTkFrame(
        parent, fg_color=SETTINGS_CARD_FG, bg_color=SETTINGS_CARD_BG, corner_radius=8
    )
    card.grid(row=row, column=0, padx=6, pady=5, sticky="ew")

    controls_row = ctk.CTkFrame(card, fg_color="transparent")
    controls_row.pack(fill="x", padx=14, pady=8)

    ctk.CTkLabel(
        controls_row, text="Шрифт:", font=("Arial", 13, "bold")
    ).pack(side="left", padx=(0, 8))

    app.font_menu = ctk.CTkOptionMenu(
        controls_row,
        values=["Consolas", "Courier New", "Segoe UI", "Arial"],
        width=135,
        height=28,
        command=app.change_font_family,
    )
    app.font_menu.set(app.font_family)
    app.font_menu.pack(side="left", padx=(0, 18))

    ctk.CTkLabel(
        controls_row, text="Размер:", font=("Arial", 13, "bold")
    ).pack(side="left", padx=(0, 8))

    app.font_slider = ctk.CTkSlider(
        controls_row,
        from_=12,
        to=22,
        number_of_steps=10,
        width=160,
        command=app.change_font_size,
    )
    app.font_slider.set(app.font_size)
    app.font_slider.pack(side="left", padx=(0, 10))

    app.font_size_label = ctk.CTkLabel(
        controls_row, text=f"{app.font_size} px", font=("Arial", 13, "bold")
    )
    app.font_size_label.pack(side="left")


def build_corrupt_markers_card(parent, app, row: int):
    card = ctk.CTkFrame(
        parent, fg_color=SETTINGS_CARD_FG, bg_color=SETTINGS_CARD_BG, corner_radius=8
    )
    card.grid(row=row, column=0, padx=6, pady=5, sticky="ew")
    card.grid_columnconfigure(0, weight=1)

    top = ctk.CTkFrame(card, fg_color="transparent")
    top.grid(row=0, column=0, padx=14, pady=(6, 2), sticky="ew")

    ctk.CTkLabel(
        top,
        text="Стоп-фразы обрыва кода в чате (через запятую или ;):",
        font=("Arial", 12, "bold"),
        text_color=("#e65100", "#ffb74d"),
    ).pack(side="left")

    app.corrupt_status_label = ctk.CTkLabel(
        top,
        text="",
        font=("Consolas", 12, "bold"),
        text_color=("#2e7d32", "#81c784"),
    )
    app.corrupt_status_label.pack(side="right")

    bottom = ctk.CTkFrame(card, fg_color="transparent")
    bottom.grid(row=1, column=0, padx=14, pady=(2, 8), sticky="ew")
    bottom.grid_columnconfigure(0, weight=1)

    app.corrupt_markers_entry = ctk.CTkEntry(bottom, height=30, font=("Consolas", 12))
    app.corrupt_markers_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")
    markers = getattr(app, "corrupt_markers", DEFAULT_CORRUPT_MARKERS)
    app.corrupt_markers_entry.insert(0, ", ".join(markers))

    ctk.CTkButton(
        bottom,
        text="Сохранить",
        width=95,
        height=30,
        font=("Arial", 12, "bold"),
        command=app.save_corrupt_markers_from_ui,
    ).grid(row=0, column=1)


def build_tag_prefix_card(parent, app, row: int):
    card = ctk.CTkFrame(
        parent, fg_color=SETTINGS_CARD_FG, bg_color=SETTINGS_CARD_BG, corner_radius=8
    )
    card.grid(row=row, column=0, padx=6, pady=5, sticky="ew")
    card.grid_columnconfigure(0, weight=1)

    top = ctk.CTkFrame(card, fg_color="transparent")
    top.grid(row=0, column=0, padx=14, pady=(6, 2), sticky="ew")

    ctk.CTkLabel(
        top,
        text="Префикс служебных тегов (латиница, цифры, _ и -):",
        font=("Arial", 12, "bold"),
        text_color=("#1565C0", "#64b5f6"),
    ).pack(side="left")

    app.tag_prefix_status_label = ctk.CTkLabel(
        top,
        text="",
        font=("Consolas", 12, "bold"),
        text_color=("#2e7d32", "#81c784"),
    )
    app.tag_prefix_status_label.pack(side="right")

    bottom = ctk.CTkFrame(card, fg_color="transparent")
    bottom.grid(row=1, column=0, padx=14, pady=(2, 4), sticky="ew")
    bottom.grid_columnconfigure(0, weight=1)

    app.tag_prefix_entry = ctk.CTkEntry(bottom, height=30, font=("Consolas", 12))
    app.tag_prefix_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")
    current_prefix = getattr(app, "tag_prefix", DEFAULT_TAG_PREFIX)
    app.tag_prefix_entry.insert(0, current_prefix)

    ctk.CTkButton(
        bottom,
        text="Сохранить",
        width=95,
        height=30,
        font=("Arial", 12, "bold"),
        command=app.save_tag_prefix_from_ui,
    ).grid(row=0, column=1)

    app.tag_preview_label = ctk.CTkLabel(
        card,
        text=f"Текущий формат: <{current_prefix}.start> / <{current_prefix}.file:...> / <{current_prefix}.end>",
        font=("Consolas", 11),
        text_color=("gray40", "gray65"),
        anchor="w",
    )
    app.tag_preview_label.grid(row=2, column=0, padx=14, pady=(0, 8), sticky="ew")
