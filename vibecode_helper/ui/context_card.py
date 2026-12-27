from typing import Callable
import customtkinter as ctk


def create_preset_card(
    parent,
    row_idx: int,
    preset: dict,
    on_toggle_select: Callable[[int, bool], None],
    on_analyze: Callable[[dict], None],
    on_copy_text: Callable[[dict], None],
    on_copy_file: Callable[[dict], None],
    on_edit: Callable[[int], None],
    on_delete: Callable[[int], None],
) -> ctk.CTkLabel:
    """Создаёт одну строку-плашку шаблона с чекбоксом группы и возвращает лейбл статистики."""
    card = ctk.CTkFrame(
        parent,
        fg_color=("gray95", "#2b2b2b"),
        corner_radius=8,
        border_width=1,
        border_color=("gray75", "#3d3d3d"),
    )
    card.grid(row=row_idx, column=0, padx=4, pady=4, sticky="ew")
    card.grid_columnconfigure(1, weight=1)

    # Колонка 0: Чекбокс выбора плашки для группового копирования
    sel_var = ctk.BooleanVar(value=bool(preset.get("selected", False)))
    ctk.CTkCheckBox(
        card,
        text="",
        width=24,
        variable=sel_var,
        command=lambda i=row_idx, v=sel_var: on_toggle_select(i, v.get()),
    ).grid(row=0, column=0, padx=(10, 2), pady=8)

    # Колонка 1: Название и правила шаблона
    info_box = ctk.CTkFrame(card, fg_color="transparent")
    info_box.grid(row=0, column=1, padx=(2, 6), pady=5, sticky="ew")

    ctk.CTkLabel(
        info_box,
        text=preset["name"],
        font=("Consolas", 14, "bold"),
        anchor="w",
    ).pack(anchor="w")

    mode_badge = "ТОЛЬКО" if preset.get("include_only") else "КРОМЕ"
    start_lbl = preset.get("start_path", ".")
    patterns_preview = preset.get("patterns", "").replace("\n", ", ")
    if len(patterns_preview) > 34:
        patterns_preview = patterns_preview[:31] + "..."

    sub_text = f"Папка: {start_lbl} | {mode_badge}: {patterns_preview or '—'}"
    ctk.CTkLabel(
        info_box,
        text=sub_text,
        font=("Consolas", 11),
        text_color=("gray35", "gray70"),
        anchor="w",
    ).pack(anchor="w")

    # Колонка 2: Выделенный цветной бейдж со статистикой (токены и строки)
    stat_badge = ctk.CTkFrame(
        card,
        fg_color=("gray88", "#20262e"),
        corner_radius=6,
        border_width=1,
        border_color=("gray75", "#2f3b4a"),
    )
    stat_badge.grid(row=0, column=2, padx=(4, 6), pady=6)

    stat_lbl = ctk.CTkLabel(
        stat_badge,
        text="⏳ расчёт...",
        font=("Consolas", 11, "bold"),
        text_color=("#1565C0", "#64b5f6"),
        padx=8,
        pady=4,
    )
    stat_lbl.pack()

    # Колонка 3: Компактная кнопка перехода в аналитику (📊)
    ctk.CTkButton(
        card,
        text="📊",
        width=34,
        height=34,
        font=("Arial", 14),
        fg_color="#4527A0",
        hover_color="#311B92",
        text_color="white",
        command=lambda p=preset: on_analyze(p),
    ).grid(row=0, column=3, padx=3, pady=6)

    # Колонка 4: Копировать как текст
    ctk.CTkButton(
        card,
        text="📋 Текст",
        width=88,
        height=34,
        font=("Arial", 12, "bold"),
        fg_color="#1565C0",
        hover_color="#0D47A1",
        command=lambda p=preset: on_copy_text(p),
    ).grid(row=0, column=4, padx=3, pady=6)

    # Колонка 5: Копировать как файл (.txt в буфер)
    ctk.CTkButton(
        card,
        text="📄 Файл",
        width=88,
        height=34,
        font=("Arial", 12, "bold"),
        fg_color="#00695C",
        hover_color="#004D40",
        command=lambda p=preset: on_copy_file(p),
    ).grid(row=0, column=5, padx=3, pady=6)

    # Колонка 6: Редактирование
    ctk.CTkButton(
        card,
        text="✎",
        width=30,
        height=34,
        font=("Arial", 14),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#505050"),
        text_color=("gray10", "white"),
        command=lambda i=row_idx: on_edit(i),
    ).grid(row=0, column=6, padx=3, pady=6)

    # Колонка 7: Удаление
    ctk.CTkButton(
        card,
        text="✕",
        width=30,
        height=34,
        font=("Arial", 13, "bold"),
        fg_color="#8e2424",
        hover_color="#b71c1c",
        command=lambda i=row_idx: on_delete(i),
    ).grid(row=0, column=7, padx=(3, 8), pady=6)

    return stat_lbl
