import customtkinter as ctk
from ..config import DEFAULT_CORRUPT_MARKERS
from .hotkeys_dialog import DEFAULT_HOTKEYS


def build_settings_tab_layout(app):
    """Создаёт все UI-элементы вкладки «⚙ Настройки»."""
    app.tab_settings.grid_columnconfigure(0, weight=1)
    app.tab_settings.grid_rowconfigure(0, weight=1)

    scroll = ctk.CTkScrollableFrame(app.tab_settings, fg_color="transparent")
    scroll.grid(row=0, column=0, padx=4, pady=2, sticky="nsew")
    scroll.grid_columnconfigure(0, weight=1)

    # Карточка 1: Рабочая директория
    root_card = ctk.CTkFrame(
        scroll, fg_color=("gray88", "#242424"), corner_radius=8
    )
    root_card.grid(row=0, column=0, padx=6, pady=(4, 5), sticky="ew")

    ctk.CTkLabel(
        root_card,
        text="Рабочая директория (только на текущую сессию):",
        font=("Arial", 13, "bold"),
    ).pack(anchor="w", padx=14, pady=(6, 3))

    dir_row = ctk.CTkFrame(root_card, fg_color="transparent")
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

    # Карточка 2: Горячие клавиши
    hk_card = ctk.CTkFrame(
        scroll, fg_color=("gray88", "#242424"), corner_radius=8
    )
    hk_card.grid(row=1, column=0, padx=6, pady=5, sticky="ew")

    hk_row = ctk.CTkFrame(hk_card, fg_color="transparent")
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

    # Карточка 3: Тема, глубина истории и поиск маркера пути
    mid_card = ctk.CTkFrame(
        scroll, fg_color=("gray88", "#242424"), corner_radius=8
    )
    mid_card.grid(row=2, column=0, padx=6, pady=5, sticky="ew")

    theme_row = ctk.CTkFrame(mid_card, fg_color="transparent")
    theme_row.pack(fill="x", padx=14, pady=(8, 4))

    ctk.CTkLabel(
        theme_row, text="Тема интерфейса:", font=("Arial", 13, "bold")
    ).pack(side="left", padx=(0, 12))

    app.theme_switch = ctk.CTkSegmentedButton(
        theme_row,
        values=["🌙 Тёмная", "☀ Светлая"],
        width=210,
        height=28,
        font=("Arial", 12),
        command=app.change_theme,
    )
    app.theme_switch.set(
        "☀ Светлая" if app.appearance_mode == "light" else "🌙 Тёмная"
    )
    app.theme_switch.pack(side="left")

    hist_row = ctk.CTkFrame(mid_card, fg_color="transparent")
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

    marker_row = ctk.CTkFrame(mid_card, fg_color="transparent")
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

    # Карточка 4: Настройки шрифта
    font_card = ctk.CTkFrame(
        scroll, fg_color=("gray88", "#242424"), corner_radius=8
    )
    font_card.grid(row=3, column=0, padx=6, pady=5, sticky="ew")

    controls_row = ctk.CTkFrame(font_card, fg_color="transparent")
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

    # Карточка 5: Стоп-фразы разрыва разметки чата
    corrupt_card = ctk.CTkFrame(
        scroll, fg_color=("gray88", "#242424"), corner_radius=8
    )
    corrupt_card.grid(row=4, column=0, padx=6, pady=5, sticky="ew")
    corrupt_card.grid_columnconfigure(0, weight=1)

    corrupt_top = ctk.CTkFrame(corrupt_card, fg_color="transparent")
    corrupt_top.grid(row=0, column=0, padx=14, pady=(6, 2), sticky="ew")

    ctk.CTkLabel(
        corrupt_top,
        text="Стоп-фразы обрыва кода в чате (через запятую или ;):",
        font=("Arial", 12, "bold"),
        text_color=("#e65100", "#ffb74d"),
    ).pack(side="left")

    app.corrupt_status_label = ctk.CTkLabel(
        corrupt_top,
        text="",
        font=("Consolas", 12, "bold"),
        text_color=("#2e7d32", "#81c784"),
    )
    app.corrupt_status_label.pack(side="right")

    corrupt_bottom = ctk.CTkFrame(corrupt_card, fg_color="transparent")
    corrupt_bottom.grid(row=1, column=0, padx=14, pady=(2, 8), sticky="ew")
    corrupt_bottom.grid_columnconfigure(0, weight=1)

    app.corrupt_markers_entry = ctk.CTkEntry(
        corrupt_bottom, height=30, font=("Consolas", 12)
    )
    app.corrupt_markers_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")
    markers = getattr(app, "corrupt_markers", DEFAULT_CORRUPT_MARKERS)
    app.corrupt_markers_entry.insert(0, ", ".join(markers))

    ctk.CTkButton(
        corrupt_bottom,
        text="Сохранить",
        width=95,
        height=30,
        font=("Arial", 12, "bold"),
        command=app.save_corrupt_markers_from_ui,
    ).grid(row=0, column=1)

    # Нижний колонтитул с версией приложения
    footer_row = ctk.CTkFrame(scroll, fg_color="transparent")
    footer_row.grid(row=5, column=0, padx=8, pady=(6, 4), sticky="ew")

    ctk.CTkLabel(
        footer_row,
        text=f"VibeCode Helper v{app.app_version}",
        font=("Consolas", 11, "bold"),
        text_color=("gray45", "gray60"),
    ).pack(side="left")
