import customtkinter as ctk
from .tooltips import attach_tooltip


def build_tests_tab_layout(app):
    """Создаёт UI-разметку вкладки «⁶ 🧪 Тесты»."""
    app.tab_tests.grid_columnconfigure(0, weight=1)
    app.tab_tests.grid_rowconfigure(2, weight=1)

    # --- Верхняя строка управления ---
    top_row = ctk.CTkFrame(app.tab_tests, fg_color="transparent")
    top_row.grid(row=0, column=0, padx=8, pady=(4, 4), sticky="ew")

    py_badge = ctk.CTkLabel(
        top_row,
        text="🐍 Python",
        font=("Consolas", 11, "bold"),
        fg_color=("#dbeafe", "#1e3a5f"),
        text_color=("#1e40af", "#93c5fd"),
        corner_radius=6,
        padx=8,
        pady=3,
    )
    py_badge.pack(side="left", padx=(0, 8))
    attach_tooltip(
        py_badge,
        "Раннер тестов предназначен для Python-проектов (pytest / .venv / uv)",
    )

    ctk.CTkLabel(
        top_row,
        text="Профиль:",
        font=("Arial", 12, "bold"),
    ).pack(side="left", padx=(0, 6))

    app.test_profile_menu = ctk.CTkOptionMenu(
        top_row,
        values=["По умолчанию (авто)"],
        width=165,
        height=30,
        font=("Consolas", 12, "bold"),
        command=app.on_test_profile_selected,
    )
    app.test_profile_menu.pack(side="left", padx=(0, 4))

    add_prof_btn = ctk.CTkButton(
        top_row,
        text="➕",
        width=28,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color="#2e7d32",
        hover_color="#1b5e20",
        command=app.open_add_test_profile_dialog,
    )
    add_prof_btn.pack(side="left", padx=(0, 3))
    attach_tooltip(add_prof_btn, "Создать профиль тестов (своя папка и свой .venv, например Backend / E2E)")

    app.edit_test_prof_btn = ctk.CTkButton(
        top_row,
        text="✎",
        width=28,
        height=30,
        font=("Arial", 12),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.open_edit_test_profile_dialog,
    )
    app.edit_test_prof_btn.pack(side="left", padx=(0, 3))
    attach_tooltip(app.edit_test_prof_btn, "Редактировать выбранный профиль тестов")

    app.del_test_prof_btn = ctk.CTkButton(
        top_row,
        text="✕",
        width=28,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color="#8e2424",
        hover_color="#b71c1c",
        command=app.delete_current_test_profile,
    )
    app.del_test_prof_btn.pack(side="left", padx=(0, 6))
    attach_tooltip(app.del_test_prof_btn, "Удалить выбранный профиль тестов")

    app.test_env_badge = ctk.CTkLabel(
        top_row,
        text="",
        font=("Consolas", 11, "bold"),
        text_color=("#1565C0", "#64b5f6"),
        padx=4,
    )
    app.test_env_badge.pack(side="left")

    clear_btn = ctk.CTkButton(
        top_row,
        text="🧹",
        width=30,
        height=30,
        font=("Arial", 13),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=app.clear_test_output,
    )
    clear_btn.pack(side="right", padx=(6, 0))
    attach_tooltip(clear_btn, "Очистить терминал тестов")

    app.stop_tests_btn = ctk.CTkButton(
        top_row,
        text="⏹ Стоп",
        width=84,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color="#c62828",
        hover_color="#8e0000",
        state="disabled",
        command=app.stop_tests_run,
    )
    app.stop_tests_btn.pack(side="right", padx=(6, 0))

    app.run_tests_btn = ctk.CTkButton(
        top_row,
        text="▶ Запустить тесты",
        width=155,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color="#2e7d32",
        hover_color="#1b5e20",
        command=app.start_tests_run,
    )
    app.run_tests_btn.pack(side="right")

    # --- Строка команды ---
    cmd_row = ctk.CTkFrame(app.tab_tests, fg_color="transparent")
    cmd_row.grid(row=1, column=0, padx=8, pady=(0, 6), sticky="ew")
    cmd_row.grid_columnconfigure(0, weight=1)

    app.test_cmd_entry = ctk.CTkEntry(
        cmd_row,
        height=30,
        font=("Consolas", 12),
    )
    app.test_cmd_entry.grid(row=0, column=0, padx=(0, 6), sticky="ew")
    app.test_cmd_entry.bind("<Return>", lambda _e: app.start_tests_run())

    detect_btn = ctk.CTkButton(
        cmd_row,
        text="🔄 Авто",
        width=74,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color="#37474F",
        hover_color="#263238",
        command=app.refresh_detected_test_command,
    )
    detect_btn.grid(row=0, column=1)
    attach_tooltip(detect_btn, "Автоматически определить .venv / uv в текущей папке проекта")

    # --- Живой терминал вывода ---
    app.test_output_box = ctk.CTkTextbox(
        app.tab_tests,
        font=("Consolas", max(11, app.font_size - 2)),
        wrap="none",
        state="disabled",
        corner_radius=8,
    )
    app.test_output_box.grid(row=2, column=0, padx=8, pady=(0, 6), sticky="nsew")

    inner_tb = getattr(app.test_output_box, "_textbox", None)
    if inner_tb is not None:
        inner_tb.tag_configure("pass_line", foreground="#66bb6a")
        inner_tb.tag_configure("fail_line", foreground="#ef5350")
        inner_tb.tag_configure("header_line", foreground="#64b5f6")

    # --- Нижняя панель статуса и копирования ---
    bottom_bar = ctk.CTkFrame(
        app.tab_tests,
        fg_color=("gray86", "#20262e"),
        corner_radius=8,
        border_width=1,
        border_color=("gray75", "#2f3b4a"),
    )
    bottom_bar.grid(row=3, column=0, padx=8, pady=(0, 6), sticky="ew")
    bottom_bar.grid_columnconfigure(0, weight=1)

    app.test_status_label = ctk.CTkLabel(
        bottom_bar,
        text="Готов к запуску автотестов",
        font=("Consolas", 12, "bold"),
        text_color=("gray35", "gray70"),
        anchor="w",
    )
    app.test_status_label.grid(row=0, column=0, padx=10, pady=8, sticky="ew")

    btns_box = ctk.CTkFrame(bottom_bar, fg_color="transparent")
    btns_box.grid(row=0, column=1, padx=10, pady=6, sticky="e")

    app.test_copy_text_btn = ctk.CTkButton(
        btns_box,
        text="📋 Текст",
        width=105,
        height=32,
        font=("Arial", 12, "bold"),
        fg_color="#1565C0",
        hover_color="#0D47A1",
        command=lambda: app.copy_test_results(as_file=False),
    )
    app.test_copy_text_btn.pack(side="left", padx=(0, 6))
    attach_tooltip(app.test_copy_text_btn, "Скопировать лог тестов как обычный текст")

    app.test_copy_file_btn = ctk.CTkButton(
        btns_box,
        text="📄 Файл",
        width=105,
        height=32,
        font=("Arial", 12, "bold"),
        fg_color="#00695C",
        hover_color="#004D40",
        command=lambda: app.copy_test_results(as_file=True),
    )
    app.test_copy_file_btn.pack(side="left")
    attach_tooltip(app.test_copy_file_btn, "Упаковать лог тестов во временный .txt и положить в буфер как файл")
