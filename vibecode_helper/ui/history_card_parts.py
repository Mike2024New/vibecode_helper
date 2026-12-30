from typing import Callable
import customtkinter as ctk
from ..history import BatchItemSnapshot, HistoryEntry
from .tooltips import attach_tooltip


def short_path(path_str: str, limit: int = 26) -> str:
    if len(path_str) <= limit:
        return path_str
    return "..." + path_str[-(limit - 3) :]


def _extract_top_level_scope(rel_path: str) -> str:
    """Возвращает директорию 1-го уровня ('backend/', 'frontend/', 'tests/') или '/' для корня."""
    normalized = rel_path.strip().replace("\\", "/").lstrip("/")
    if not normalized or "/" not in normalized:
        return "/"
    top_dir = normalized.split("/", 1)[0].strip()
    return f"{top_dir}/" if top_dir else "/"


def build_batch_paths_preview(items: list[BatchItemSnapshot], max_chars: int = 28) -> str:
    """Формирует превью корневых директорий 1-го уровня для пакета ('backend/', 'frontend/', '/')."""
    if not items:
        return ""
    unique_scopes: list[str] = []
    seen: set[str] = set()
    for it in items:
        scope = _extract_top_level_scope(it.rel_path)
        if scope not in seen:
            seen.add(scope)
            unique_scopes.append(scope)

    joined = ", ".join(unique_scopes)
    if len(joined) <= max_chars:
        return joined
    return joined[: max(8, max_chars - 3)].rstrip(", ") + "..."


def build_batch_tooltip_text(entry: HistoryEntry) -> str:
    """Формирует полный список файлов пакета для всплывающей подсказки."""
    lines = ["Кликните, чтобы раскрыть/свернуть список файлов:"]
    status_names = {
        "CREATED": "новый",
        "UPDATED": "изменён",
        "DELETED": "удалён",
        "FAILED": "ошибка",
    }
    for it in entry.batch_items:
        mark = "✖" if it.action_type == "FAILED" else ("+" if it.action_type == "CREATED" else "~")
        status_txt = status_names.get(it.action_type, "")
        if it.action_type == "FAILED" and it.error_note:
            status_txt = f"ошибка: {it.error_note}"
        suffix = f" ({status_txt})" if status_txt else ""
        lines.append(f"  [{mark}] {it.rel_path}{suffix}")
    return "\n".join(lines)


def render_batch_child_row(
    container,
    row_idx: int,
    is_last: bool,
    entry: HistoryEntry,
    item_idx: int,
    item: BatchItemSnapshot,
    on_revert_item: Callable[[HistoryEntry, int], None],
    on_open_in_explorer: Callable[[str, str], None] | None = None,
    on_open_in_notepad: Callable[[str, str], None] | None = None,
):
    """Отрисовывает одну вложенную строку файла внутри раскрытого дерева пакета."""
    is_failed = item.action_type == "FAILED"
    is_created = item.action_type == "CREATED"

    child_row = ctk.CTkFrame(
        container,
        fg_color=("#ffebee", "#3b1d1d") if is_failed else ("gray90", "#222222"),
        corner_radius=5,
        border_width=1 if is_failed else 0,
        border_color=("#ef9a9a", "#7f1d1d") if is_failed else ("gray80", "#333333"),
    )
    child_row.grid(row=row_idx, column=0, padx=(14, 6), pady=(0, 3), sticky="ew")
    child_row.grid_columnconfigure(1, weight=1)

    branch_char = "└─" if is_last else "├─"
    if is_failed:
        symbol, sym_color = "✖", ("#c62828", "#ef5350")
        status_label = f"• {item.error_note}" if item.error_note else "• ошибка"
        status_color = ("#c62828", "#ef5350")
    elif is_created:
        symbol, sym_color = "+", ("#c62828", "#ef5350")
        status_label = "• новый"
        status_color = ("#2e7d32", "#81c784")
    else:
        symbol, sym_color = "~", ("#d97706", "#fbbf24")
        status_label = "• изменён"
        status_color = ("#d97706", "#fbbf24")

    ctk.CTkLabel(
        child_row,
        text=f"{branch_char} [{symbol}]",
        font=("Consolas", 11, "bold"),
        text_color=sym_color,
        width=48,
        anchor="w",
    ).grid(row=0, column=0, padx=(6, 2), pady=3)

    info_box = ctk.CTkFrame(child_row, fg_color="transparent")
    info_box.grid(row=0, column=1, padx=4, pady=4, sticky="ew")
    info_box.grid_columnconfigure(0, weight=1)

    lbl_color = (
        ("#b71c1c", "#fca5a5")
        if is_failed
        else (("gray55", "gray50") if item.reverted else ("gray15", "gray88"))
    )
    path_lbl = ctk.CTkLabel(
        info_box,
        text=item.rel_path,
        font=("Consolas", 11),
        text_color=lbl_color,
        wraplength=230,
        justify="left",
        anchor="w",
    )
    path_lbl.grid(row=0, column=0, sticky="ew")

    def _sync_path_wrap(event, lbl=path_lbl):
        if lbl.winfo_exists():
            lbl.configure(wraplength=max(120, event.width - 6))

    info_box.bind("<Configure>", _sync_path_wrap, add="+")

    ctk.CTkLabel(
        info_box,
        text=status_label,
        font=("Consolas", 10, "bold"),
        text_color=("gray50", "gray50") if (item.reverted and not is_failed) else status_color,
        justify="left",
        anchor="w",
    ).grid(row=1, column=0, pady=(1, 0), sticky="w")

    btn_col = 2
    if on_open_in_explorer is not None:
        exp_btn = ctk.CTkButton(
            child_row,
            text="📁",
            width=24,
            height=22,
            font=("Arial", 11),
            fg_color=("gray78", "#343434"),
            hover_color=("gray68", "#484848"),
            text_color=("gray15", "gray90"),
            command=lambda root=entry.project_root, p=item.rel_path: on_open_in_explorer(root, p),
        )
        exp_btn.grid(row=0, column=btn_col, padx=(2, 0), pady=3)
        attach_tooltip(exp_btn, "Показать файл в проводнике")
        btn_col += 1

    if on_open_in_notepad is not None:
        note_btn = ctk.CTkButton(
            child_row,
            text="📝",
            width=24,
            height=22,
            font=("Arial", 11),
            fg_color=("gray78", "#343434"),
            hover_color=("gray68", "#484848"),
            text_color=("gray15", "gray90"),
            command=lambda root=entry.project_root, p=item.rel_path: on_open_in_notepad(root, p),
        )
        note_btn.grid(row=0, column=btn_col, padx=(2, 0), pady=3)
        attach_tooltip(note_btn, "Открыть файл во встроенном блокноте")
        btn_col += 1

    if is_failed:
        ctk.CTkButton(
            child_row,
            text="Ошибка",
            width=74,
            height=22,
            font=("Arial", 10, "bold"),
            fg_color=("#ffcdd2", "#5c1a1a"),
            text_color=("#b71c1c", "#fca5a5"),
            state="disabled",
        ).grid(row=0, column=btn_col, padx=(4, 5), pady=3)
    elif item.reverted:
        ctk.CTkButton(
            child_row,
            text="Откачено",
            width=74,
            height=22,
            font=("Arial", 10),
            fg_color=("gray75", "#383838"),
            text_color=("gray40", "gray60"),
            state="disabled",
        ).grid(row=0, column=btn_col, padx=(4, 5), pady=3)
    else:
        btn_fg = "#c62828" if is_created else "#d97706"
        btn_hover = "#8e0000" if is_created else "#b45309"
        ctk.CTkButton(
            child_row,
            text="↩ Откатить",
            width=74,
            height=22,
            font=("Arial", 10, "bold"),
            fg_color=btn_fg,
            hover_color=btn_hover,
            text_color="white",
            command=lambda e=entry, idx=item_idx: on_revert_item(e, idx),
        ).grid(row=0, column=btn_col, padx=(4, 5), pady=3)
