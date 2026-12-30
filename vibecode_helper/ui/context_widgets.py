import customtkinter as ctk
from .tooltips import attach_tooltip


def build_context_tab_layout(app):
    """Создаёт все UI-элементы вкладки «📦 Контекст»."""
    app.tab_context.grid_columnconfigure(0, weight=1)
    app.tab_context.grid_rowconfigure(2, weight=1)

    header_row = ctk.CTkFrame(app.tab_context, fg_color="transparent")
    header_row.grid(row=0, column=0, padx=8, pady=(4, 4), sticky="ew")

    ctk.CTkLabel(
        header_row,
        text="Шаблоны:",
        font=("Arial", 13, "bold"),
    ).pack(side="left")

    app.group_copy_text_btn = ctk.CTkButton(
        header_row,
        text="📋 Текст (0)",
        width=88,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color="#1565C0",
        hover_color="#0D47A1",
        command=lambda: app.copy_selected_group(as_file=False),
    )
    app.group_copy_text_btn.pack(side="left", padx=(6, 4))
    attach_tooltip(
        app.group_copy_text_btn,
        "Скопировать объединённый контекст отмеченных плашек как текст (без дублей)",
    )

    app.group_copy_file_btn = ctk.CTkButton(
        header_row,
        text="📄 Файл (0)",
        width=88,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color="#00695C",
        hover_color="#004D40",
        command=lambda: app.copy_selected_group(as_file=True),
    )
    app.group_copy_file_btn.pack(side="left", padx=(0, 4))
    attach_tooltip(
        app.group_copy_file_btn,
        "Упаковать контекст отмеченных плашек во временный .txt и положить в буфер как файл",
    )

    app.specific_files_btn = ctk.CTkButton(
        header_row,
        text="🎯 Файлы",
        width=78,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color="#4527A0",
        hover_color="#311B92",
        command=app.open_specific_files_dialog,
    )
    app.specific_files_btn.pack(side="left", padx=(0, 4))
    attach_tooltip(
        app.specific_files_btn,
        "Вставить ответ ИИ со списком недостающих файлов и скопировать только их",
    )

    app.save_group_tag_btn = ctk.CTkButton(
        header_row,
        text="🏷 Группа +",
        width=84,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color="#d97706",
        hover_color="#b45309",
        text_color="white",
        command=app.open_save_preset_group_dialog,
    )
    attach_tooltip(
        app.save_group_tag_btn,
        "Сохранить текущий выбор галочек как быструю группу-тег на нижней панели",
    )

    app.clear_selection_btn = ctk.CTkButton(
        header_row,
        text="✖ Снять",
        width=72,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color=("gray75", "#3a3a3a"),
        hover_color="#8e2424",
        text_color=("gray15", "gray90"),
        command=app.clear_all_preset_selections,
    )
    attach_tooltip(
        app.clear_selection_btn,
        "Снять галочки со всех выбранных плашек",
    )

    add_preset_btn = ctk.CTkButton(
        header_row,
        text="➕ Добавить",
        width=92,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color="#2e7d32",
        hover_color="#1b5e20",
        command=app.open_add_preset_dialog,
    )
    add_preset_btn.pack(side="right")
    attach_tooltip(add_preset_btn, "Создать новый шаблон сбора контекста")

    app.include_prompts_var = ctk.BooleanVar(
        value=bool(getattr(app, "include_prompts_in_context", True))
    )
    app.include_prompts_switch = ctk.CTkSwitch(
        header_row,
        text="💬 + Промпты",
        variable=app.include_prompts_var,
        font=("Arial", 11, "bold"),
        command=app.on_toggle_include_prompts,
    )
    app.include_prompts_switch.pack(side="right", padx=(0, 6))
    attach_tooltip(
        app.include_prompts_switch,
        "Автоматически добавлять отмеченные мини-промпты в конец копируемого контекста",
    )

    search_row = ctk.CTkFrame(app.tab_context, fg_color="transparent")
    search_row.grid(row=1, column=0, padx=8, pady=(0, 6), sticky="ew")
    search_row.grid_columnconfigure(0, weight=1)

    app.preset_search_entry = ctk.CTkEntry(
        search_row,
        placeholder_text="🔍 Поиск шаблона по названию (поддерживается * wildcard)...",
        height=30,
        font=("Consolas", 12),
    )
    app.preset_search_entry.grid(row=0, column=0, padx=(0, 6), sticky="ew")
    app.preset_search_entry.bind("<KeyRelease>", app.on_preset_search_changed)

    app.clear_preset_search_btn = ctk.CTkButton(
        search_row,
        text="✕",
        width=30,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.clear_preset_search,
    )
    app.clear_preset_search_btn.grid(row=0, column=1)
    attach_tooltip(app.clear_preset_search_btn, "Очистить поиск шаблонов")

    app.presets_scroll = ctk.CTkScrollableFrame(
        app.tab_context,
        height=120,
        fg_color=("gray88", "#1e1e1e"),
        corner_radius=8,
    )
    app.presets_scroll.grid(row=2, column=0, padx=8, pady=(0, 4), sticky="nsew")
    app.presets_scroll.grid_columnconfigure(0, weight=1)

    sum_bar = ctk.CTkFrame(
        app.tab_context,
        fg_color=("gray86", "#20262e"),
        corner_radius=6,
        border_width=1,
        border_color=("gray75", "#2f3b4a"),
    )
    sum_bar.grid(row=3, column=0, padx=8, pady=(0, 6), sticky="ew")
    sum_bar.grid_columnconfigure(0, weight=1)

    app.group_sum_label = ctk.CTkLabel(
        sum_bar,
        text="Группа не выбрана (отметьте плашки галочкой)",
        font=("Consolas", 12, "bold"),
        text_color=("gray40", "gray65"),
        anchor="w",
    )
    app.group_sum_label.grid(row=0, column=0, padx=10, pady=(4, 2), sticky="ew")

    app.group_tags_container = ctk.CTkFrame(sum_bar, fg_color="transparent")
    app.group_tags_container.grid(row=1, column=0, padx=8, pady=(0, 4), sticky="ew")
    app.group_tags_container.grid_remove()

    excl_frame = ctk.CTkFrame(
        app.tab_context, fg_color=("gray84", "#242424"), corner_radius=8
    )
    excl_frame.grid(row=4, column=0, padx=8, pady=(0, 6), sticky="ew")
    excl_frame.grid_columnconfigure(0, weight=1)

    excl_top = ctk.CTkFrame(excl_frame, fg_color="transparent")
    excl_top.grid(row=0, column=0, padx=10, pady=(6, 2), sticky="ew")

    ctk.CTkLabel(
        excl_top,
        text="Global Excluded (всегда скрыты в дереве и исключены из кода):",
        font=("Arial", 12, "bold"),
        text_color=("#e65100", "#ffb74d"),
    ).pack(side="left")

    app.context_status_label = ctk.CTkLabel(
        excl_top,
        text="",
        font=("Consolas", 12, "bold"),
        text_color=("#2e7d32", "#81c784"),
    )
    app.context_status_label.pack(side="right")

    excl_bottom = ctk.CTkFrame(excl_frame, fg_color="transparent")
    excl_bottom.grid(row=1, column=0, padx=10, pady=(2, 8), sticky="ew")
    excl_bottom.grid_columnconfigure(0, weight=1)

    app.global_excl_entry = ctk.CTkEntry(
        excl_bottom, height=32, font=("Consolas", 12)
    )
    app.global_excl_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")
    app.global_excl_entry.insert(0, ", ".join(app.global_excludes))

    save_excl_btn = ctk.CTkButton(
        excl_bottom,
        text="Сохранить",
        width=95,
        height=32,
        font=("Arial", 12, "bold"),
        command=app.save_global_excludes_from_ui,
    )
    save_excl_btn.grid(row=0, column=1)
    attach_tooltip(save_excl_btn, "Сохранить список глобальных исключений и пересчитать токены")
