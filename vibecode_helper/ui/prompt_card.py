from typing import Callable
import customtkinter as ctk
from .tooltips import attach_tooltip


def format_selected_prompts(prompts: list[dict]) -> tuple[str, int]:
    """Собирает включённые галочкой промпты в единый структурированный блок."""
    active = [p for p in prompts if p.get("enabled", True) and p.get("text", "").strip()]
    if not active:
        return "", 0

    lines = [
        "----------------------------------------------",
        "VibeCodeHelper (prompts):",
    ]
    for idx, item in enumerate(active, start=1):
        name = item.get("name", f"Промпт {idx}").strip()
        body = item.get("text", "").strip()
        lines.append(f"{idx}. [{name}]: {body}")
    lines.append("----------------------------------------------")

    return "\n".join(lines), len(active)


def create_prompt_card(
    parent,
    row_idx: int,
    prompt_item: dict,
    on_toggle: Callable[[int, bool], None],
    on_edit_or_view: Callable[[int], None],
    on_delete: Callable[[int], None],
):
    """Создаёт одну плашку мини-промпта с чекбоксом и кнопками управления."""
    is_system = bool(prompt_item.get("is_system", False))

    card = ctk.CTkFrame(
        parent,
        fg_color=("gray95", "#2b2b2b"),
        corner_radius=8,
        border_width=1,
        border_color=("#90caf9", "#2c4c6e") if is_system else ("gray75", "#3d3d3d"),
    )
    card.grid(row=row_idx, column=0, padx=4, pady=4, sticky="ew")
    card.grid_columnconfigure(1, weight=1)

    # Чекбокс включения/выключения промпта
    var = ctk.BooleanVar(value=bool(prompt_item.get("enabled", True)))
    chk = ctk.CTkCheckBox(
        card,
        text="",
        width=24,
        variable=var,
        command=lambda i=row_idx, v=var: on_toggle(i, v.get()),
    )
    chk.grid(row=0, column=0, padx=(10, 4), pady=8)
    attach_tooltip(chk, "Включить или выключить этот промпт при копировании")

    # Название и превью текста промпта
    info_box = ctk.CTkFrame(card, fg_color="transparent")
    info_box.grid(row=0, column=1, padx=(2, 8), pady=5, sticky="ew")

    title_row = ctk.CTkFrame(info_box, fg_color="transparent")
    title_row.pack(fill="x", anchor="w")

    ctk.CTkLabel(
        title_row,
        text=prompt_item.get("name", "Без названия"),
        font=("Consolas", 13, "bold"),
        anchor="w",
    ).pack(side="left")

    if is_system:
        ctk.CTkLabel(
            title_row,
            text="🔒 Системный",
            font=("Arial", 10, "bold"),
            text_color=("#1565C0", "#64b5f6"),
            padx=8,
        ).pack(side="left")

    preview = prompt_item.get("text", "").replace("\n", " ").strip()
    if len(preview) > 78:
        preview = preview[:75] + "..."

    ctk.CTkLabel(
        info_box,
        text=preview,
        font=("Consolas", 11),
        text_color=("gray35", "gray70"),
        anchor="w",
    ).pack(anchor="w")

    # Кнопка просмотра (для системного) или редактирования (для пользовательского)
    view_edit_btn = ctk.CTkButton(
        card,
        text="👁" if is_system else "✎",
        width=32,
        height=32,
        font=("Arial", 14),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#505050"),
        text_color=("gray10", "white"),
        command=lambda i=row_idx: on_edit_or_view(i),
    )
    view_edit_btn.grid(row=0, column=2, padx=3, pady=6)
    attach_tooltip(
        view_edit_btn,
        "Просмотреть текст системного промпта" if is_system else "Редактировать мини-промпт",
    )

    # Для пользовательских промптов — кнопка удаления; для системного — замочек
    if is_system:
        lock_btn = ctk.CTkButton(
            card,
            text="🔒",
            width=32,
            height=32,
            font=("Arial", 12),
            fg_color=("gray82", "#2f2f2f"),
            text_color=("gray45", "gray55"),
            state="disabled",
        )
        lock_btn.grid(row=0, column=3, padx=(3, 8), pady=6)
        attach_tooltip(lock_btn, "Системный промпт защищён от удаления")
    else:
        del_btn = ctk.CTkButton(
            card,
            text="✕",
            width=32,
            height=32,
            font=("Arial", 13, "bold"),
            fg_color="#8e2424",
            hover_color="#b71c1c",
            command=lambda i=row_idx: on_delete(i),
        )
        del_btn.grid(row=0, column=3, padx=(3, 8), pady=6)
        attach_tooltip(del_btn, "Удалить мини-промпт")
