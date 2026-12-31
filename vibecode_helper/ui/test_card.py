from typing import Callable
import customtkinter as ctk

from ..test_runner import detect_project_test_command
from .tooltips import attach_tooltip

def create_test_profile_card(
    parent,
    row_idx: int,
    profile: dict,
    project_root: str,
    is_busy: bool,
    on_toggle_select: Callable[[int, bool], None],
    on_run_single: Callable[[dict], None],
    on_edit: Callable[[int], None],
    on_delete: Callable[[int], None],
):
    """Создаёт плашку профиля тестов с чекбоксом группировки и кнопкой запуска."""
    card = ctk.CTkFrame(
        parent,
        fg_color=("gray95", "#2b2b2b"),
        corner_radius=8,
        border_width=1,
        border_color=("gray75", "#3d3d3d"),
    )
    card.grid(row=row_idx, column=0, padx=4, pady=3, sticky="ew")
    card.grid_columnconfigure(1, weight=1)

    sel_var = ctk.BooleanVar(value=bool(profile.get("selected", False)))
    chk = ctk.CTkCheckBox(
        card,
        text="",
        width=24,
        variable=sel_var,
        command=lambda i=row_idx, v=sel_var: on_toggle_select(i, v.get()),
    )
    chk.grid(row=0, column=0, padx=(10, 2), pady=6)
    attach_tooltip(chk, "Отметить для последовательного запуска нескольких наборов тестов")

    info_box = ctk.CTkFrame(card, fg_color="transparent")
    info_box.grid(row=0, column=1, padx=(2, 8), pady=4, sticky="ew")

    ctk.CTkLabel(
        info_box,
        text=profile.get("name", "Тесты"),
        font=("Consolas", 13, "bold"),
        anchor="w",
    ).pack(anchor="w")

    work_dir = profile.get("work_dir", ".")
    venv_path = profile.get("venv_path", "")
    pytest_args = profile.get("pytest_args", "-v")
    cmd_str, env_hint = detect_project_test_command(
        project_root,
        work_dir=work_dir,
        venv_path=venv_path,
        pytest_args=pytest_args,
    )

    sub_text = f"Папка: {work_dir} | Среда: {env_hint} | pytest {pytest_args}"
    if len(sub_text) > 74:
        sub_text = sub_text[:71] + "..."

    ctk.CTkLabel(
        info_box,
        text=sub_text,
        font=("Consolas", 11),
        text_color=("gray35", "gray70"),
        anchor="w",
    ).pack(anchor="w")

    run_btn = ctk.CTkButton(
        card,
        text="▶ Запуск",
        width=86,
        height=30,
        font=("Arial", 11, "bold"),
        fg_color="#2e7d32",
        hover_color="#1b5e20",
        state="disabled" if is_busy else "normal",
        command=lambda item=profile: on_run_single(item),
    )
    run_btn.grid(row=0, column=2, padx=3, pady=6)
    attach_tooltip(run_btn, f"Запустить профиль:\n$ {cmd_str}")

    edit_btn = ctk.CTkButton(
        card,
        text="✎",
        width=30,
        height=30,
        font=("Arial", 13),
        fg_color=("gray78", "#3a3a3a"),
        hover_color=("gray68", "#505050"),
        text_color=("gray10", "white"),
        command=lambda i=row_idx: on_edit(i),
    )
    edit_btn.grid(row=0, column=3, padx=3, pady=6)
    attach_tooltip(edit_btn, "Редактировать профиль тестов")

    del_btn = ctk.CTkButton(
        card,
        text="✕",
        width=30,
        height=30,
        font=("Arial", 12, "bold"),
        fg_color="#8e2424",
        hover_color="#b71c1c",
        command=lambda i=row_idx: on_delete(i),
    )
    del_btn.grid(row=0, column=4, padx=(3, 8), pady=6)
    attach_tooltip(del_btn, "Удалить профиль тестов")
