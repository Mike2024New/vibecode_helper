import customtkinter as ctk
from .tooltips import attach_tooltip


def build_stt_model_dialog_ui(dialog):
    """Создаёт все UI-элементы модального окна выбора и загрузки моделей STT."""
    dialog.grid_columnconfigure(0, weight=1)
    dialog.grid_rowconfigure(2, weight=1)

    top_row = ctk.CTkFrame(dialog, fg_color="transparent")
    top_row.grid(row=0, column=0, padx=16, pady=(12, 4), sticky="ew")

    ctk.CTkLabel(
        top_row,
        text="Локальные модели распознавания речи (Hugging Face / ONNX):",
        font=("Arial", 13, "bold"),
    ).pack(side="left")

    dialog.refresh_btn = ctk.CTkButton(
        top_row,
        text="🔄 Обновить",
        width=96,
        height=28,
        font=("Arial", 11, "bold"),
        fg_color="#37474F",
        hover_color="#263238",
        command=dialog.refresh_models_list,
    )
    dialog.refresh_btn.pack(side="right")
    attach_tooltip(dialog.refresh_btn, "Пересканировать папку models/")

    models_path_str = str(dialog.parent_app.stt_engine.models_root)
    ctk.CTkLabel(
        dialog,
        text=f"Папка моделей: {models_path_str}",
        font=("Consolas", 11),
        text_color=("gray35", "gray70"),
        anchor="w",
    ).grid(row=1, column=0, padx=16, pady=(0, 6), sticky="ew")

    dialog.models_scroll = ctk.CTkScrollableFrame(
        dialog,
        fg_color=("gray88", "#1e1e1e"),
        corner_radius=8,
    )
    dialog.models_scroll.grid(row=2, column=0, padx=16, pady=(0, 8), sticky="nsew")
    dialog.models_scroll.grid_columnconfigure(0, weight=1)

    dialog.dl_frame = ctk.CTkFrame(
        dialog,
        fg_color=("gray86", "#20262e"),
        corner_radius=8,
        border_width=1,
        border_color=("gray75", "#2f3b4a"),
    )
    dialog.dl_frame.grid(row=3, column=0, padx=16, pady=(0, 8), sticky="ew")
    dialog.dl_frame.grid_columnconfigure(0, weight=1)

    dialog.dl_status_label = ctk.CTkLabel(
        dialog.dl_frame,
        text="Выберите установленную модель или нажмите «⬇ INT8» / «⬇ Полная» для скачивания",
        font=("Consolas", 11, "bold"),
        text_color=("gray35", "gray75"),
        anchor="w",
    )
    dialog.dl_status_label.grid(row=0, column=0, padx=10, pady=(6, 2), sticky="ew")

    dialog.pause_btn = ctk.CTkButton(
        dialog.dl_frame,
        text="⏹ Пауза",
        width=84,
        height=26,
        font=("Arial", 11, "bold"),
        fg_color="#c62828",
        hover_color="#8e0000",
        command=dialog.pause_download,
    )
    dialog.pause_btn.grid(row=0, column=1, rowspan=2, padx=(6, 10), pady=6)
    dialog.pause_btn.grid_remove()

    dialog.dl_progress_bar = ctk.CTkProgressBar(dialog.dl_frame, height=8)
    dialog.dl_progress_bar.set(0)
    dialog.dl_progress_bar.grid(row=1, column=0, padx=10, pady=(2, 8), sticky="ew")

    quant_card = ctk.CTkFrame(
        dialog,
        fg_color=("gray86", "#242424"),
        corner_radius=8,
    )
    quant_card.grid(row=4, column=0, padx=16, pady=(0, 10), sticky="ew")

    ctk.CTkLabel(
        quant_card,
        text="Точность весов:",
        font=("Arial", 12, "bold"),
    ).pack(side="left", padx=(12, 8), pady=8)

    dialog.quant_switch = ctk.CTkSegmentedButton(
        quant_card,
        values=["⚡ INT8 (быстрее)", "🎯 FP32 (точнее)"],
        width=240,
        height=28,
        font=("Arial", 12),
    )
    is_int8 = bool(getattr(dialog.parent_app, "stt_prefer_int8", True))
    dialog.quant_switch.set("⚡ INT8 (быстрее)" if is_int8 else "🎯 FP32 (точнее)")
    dialog.quant_switch.pack(side="left", pady=8)

    dialog.verify_sha_var = ctk.BooleanVar(value=bool(getattr(dialog, "_verify_sha256", False)))
    dialog.verify_sha_chk = ctk.CTkCheckBox(
        quant_card,
        text="🔒 Проверка SHA-256",
        variable=dialog.verify_sha_var,
        font=("Arial", 11, "bold"),
        command=dialog.on_toggle_verify_sha256,
    )
    dialog.verify_sha_chk.pack(side="right", padx=(8, 12), pady=8)
    attach_tooltip(
        dialog.verify_sha_chk,
        "Сверять SHA-256 хеш-суммы файлов из stt_models_manifest.json при скачивании",
    )

    btn_row = ctk.CTkFrame(dialog, fg_color="transparent")
    btn_row.grid(row=5, column=0, padx=16, pady=(0, 14), sticky="ew")

    ctk.CTkButton(
        btn_row,
        text="Закрыть",
        width=95,
        height=34,
        font=("Arial", 12),
        fg_color=("gray75", "#3a3a3a"),
        hover_color=("gray65", "#4a4a4a"),
        text_color=("gray10", "white"),
        command=dialog._on_dialog_close,
    ).pack(side="right", padx=(8, 0))

    dialog.apply_btn = ctk.CTkButton(
        btn_row,
        text="✔ Применить",
        width=125,
        height=34,
        font=("Arial", 12, "bold"),
        fg_color="#2e7d32",
        hover_color="#1b5e20",
        command=dialog.on_apply,
    )
    dialog.apply_btn.pack(side="right")
