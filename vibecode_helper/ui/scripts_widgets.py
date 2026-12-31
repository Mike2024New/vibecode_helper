import customtkinter as ctk
from .tooltips import attach_tooltip


def build_scripts_tab_layout(app):
    """Создаёт UI-разметку вкладки «⁷ ⚡ Скрипты» (плашки команд + живой терминал)."""
    app.tab_scripts.grid_columnconfigure(0, weight=1)
    app.tab_scripts.grid_rowconfigure(1, weight=1)
    app.tab_scripts.grid_rowconfigure(2, weight=1)

    # --- Верхняя панель ---
    top_row = ctk.CTkFrame(app.tab_scripts, fg_color="transparent")
    top_row.grid(row=0, column=0, padx=8, pady=(4, 4), sticky="ew")

    ctk.CTkLabel(
        top_row,
        text="Скрипты и команды:",
        font=("Arial", 13, "bold"),
    ).pack(side="left", padx=(0, 8))

    app.run_scripts_group_btn = ctk.CTkButton(
        top_row,
        text="▶ Запустить группу (0)",
        width=165,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color="#1565C0",
        hover_color="#0D47A1",
        command=app.start_selected_scripts_group,
    )
    attach_tooltip(app.run_scripts_group_btn, "Последовательно выполнить все отмеченные галочкой скрипты")

    app.clear_scripts_sel_btn = ctk.CTkButton(
        top_row,
        text="✖ Снять",
        width=72,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color=("gray75", "#3a3a3a"),
        hover_color="#8e2424",
        text_color=("gray15", "gray90"),
        command=app.clear_all_script_selections,
    )
    attach_tooltip(app.clear_scripts_sel_btn, "Снять выделение со всех скриптов")

    add_btn = ctk.CTkButton(
        top_row,
        text="➕ Добавить",
        width=96,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color="#2e7d32",
        hover_color="#1b5e20",
        command=app.open_add_script_dialog,
    )
    add_btn.pack(side="right", padx=(6, 0))
    attach_tooltip(add_btn, "Создать новую плашку команды или скрипта")

    clear_out_btn = ctk.CTkButton(
        top_row,
        text="🧹",
        width=30,
        height=30,
        font=("Arial", 13),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.clear_scripts_output,
    )
    clear_out_btn.pack(side="right", padx=(6, 0))
    attach_tooltip(clear_out_btn, "Очистить терминал вывода")

    app.stop_script_btn = ctk.CTkButton(
        top_row,
        text="⏹ Стоп",
        width=82,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color="#c62828",
        hover_color="#8e0000",
        state="disabled",
        command=app.stop_script_execution,
    )
    app.stop_script_btn.pack(side="right")

    # --- Список плашек скриптов ---
    app.scripts_scroll = ctk.CTkScrollableFrame(
        app.tab_scripts,
        height=115,
        fg_color=("gray88", "#1e1e1e"),
        corner_radius=8,
    )
    app.scripts_scroll.grid(row=1, column=0, padx=8, pady=(0, 6), sticky="nsew")
    app.scripts_scroll.grid_columnconfigure(0, weight=1)

    # --- Терминал вывода в реальном времени ---
    app.scripts_output_box = ctk.CTkTextbox(
        app.tab_scripts,
        font=("Consolas", max(11, app.font_size - 2)),
        wrap="none",
        state="disabled",
        corner_radius=8,
    )
    app.scripts_output_box.grid(row=2, column=0, padx=8, pady=(0, 6), sticky="nsew")

    inner_tb = getattr(app.scripts_output_box, "_textbox", None)
    if inner_tb is not None:
        inner_tb.tag_configure("ok_line", foreground="#66bb6a")
        inner_tb.tag_configure("err_line", foreground="#ef5350")
        inner_tb.tag_configure("cmd_line", foreground="#64b5f6")

    # --- Нижняя панель статуса и копирования ---
    bottom_bar = ctk.CTkFrame(
        app.tab_scripts,
        fg_color=("gray86", "#20262e"),
        corner_radius=8,
        border_width=1,
        border_color=("gray75", "#2f3b4a"),
    )
    bottom_bar.grid(row=3, column=0, padx=8, pady=(0, 6), sticky="ew")
    bottom_bar.grid_columnconfigure(0, weight=1)

    app.scripts_status_label = ctk.CTkLabel(
        bottom_bar,
        text="Готов к запуску скриптов и команд",
        font=("Consolas", 12, "bold"),
        text_color=("gray35", "gray70"),
        anchor="w",
    )
    app.scripts_status_label.grid(row=0, column=0, padx=10, pady=8, sticky="ew")

    btns_box = ctk.CTkFrame(bottom_bar, fg_color="transparent")
    btns_box.grid(row=0, column=1, padx=10, pady=6, sticky="e")

    app.scripts_copy_text_btn = ctk.CTkButton(
        btns_box,
        text="📋 Текст",
        width=105,
        height=32,
        font=("Arial", 12, "bold"),
        fg_color="#1565C0",
        hover_color="#0D47A1",
        command=lambda: app.copy_scripts_output(as_file=False),
    )
    app.scripts_copy_text_btn.pack(side="left", padx=(0, 6))
    attach_tooltip(app.scripts_copy_text_btn, "Скопировать вывод терминала как обычный текст")

    app.scripts_copy_file_btn = ctk.CTkButton(
        btns_box,
        text="📄 Файл",
        width=105,
        height=32,
        font=("Arial", 12, "bold"),
        fg_color="#00695C",
        hover_color="#004D40",
        command=lambda: app.copy_scripts_output(as_file=True),
    )
    app.scripts_copy_file_btn.pack(side="left")
    attach_tooltip(app.scripts_copy_file_btn, "Упаковать вывод терминала во временный .txt и положить в буфер как файл")
