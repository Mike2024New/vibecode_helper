from typing import Callable
import customtkinter as ctk
from ..history import HistoryEntry
from .history_card_parts import (
    build_batch_paths_preview,
    build_batch_tooltip_text,
    render_batch_child_row,
    short_path,
)
from .tooltips import attach_tooltip

SINGLE_ACTION_LABELS: dict[str, tuple[str, tuple[str, str]]] = {
    "CREATED": ("• новый", ("#2e7d32", "#81c784")),
    "UPDATED": ("• изменён", ("#1565c0", "#64b5f6")),
    "DELETED": ("• удалён", ("#c62828", "#ef5350")),
    "FAILED": ("• ошибка", ("#c62828", "#ef5350")),
}


def _resolve_card_colors(is_batch: bool, is_failed: bool, has_batch_errors: bool, all_batch_failed: bool):
    if is_failed or all_batch_failed:
        return ("#ffebee", "#3a1c1c"), ("#e57373", "#8e2424")
    if has_batch_errors:
        return ("gray95", "#2c242b"), ("#ef9a9a", "#7f2737")
    if is_batch:
        return ("gray95", "#2a2a2a"), ("#ce93d8", "#4a2c5a")
    return ("gray95", "#2a2a2a"), ("gray78", "#3a3a3a")


def create_history_row(
    parent,
    row_idx: int,
    entry: HistoryEntry,
    on_revert: Callable[[HistoryEntry], None],
    on_toggle_expand: Callable[[HistoryEntry], None] | None = None,
    on_revert_batch_item: Callable[[HistoryEntry, int], None] | None = None,
    on_copy_error_report: Callable[[HistoryEntry], None] | None = None,
    on_open_in_explorer: Callable[[str, str], None] | None = None,
    on_open_in_notepad: Callable[[str, str], None] | None = None,
):
    """Создаёт компактную карточку операции (одиночной, ошибочной или раскрываемого пакета)."""
    badge_map = {
        "CREATED": ("+", ("#2e7d32", "#81c784")),
        "UPDATED": ("~", ("#1565c0", "#64b5f6")),
        "DELETED": ("-", ("#c62828", "#ef5350")),
        "BATCH": ("📦", ("#6a1b9a", "#ce93d8")),
        "FAILED": ("✖", ("#c62828", "#ef5350")),
    }

    is_batch = entry.action_type == "BATCH"
    is_failed = entry.action_type == "FAILED"
    has_batch_errors = is_batch and any(it.action_type == "FAILED" for it in entry.batch_items)
    all_batch_failed = (
        is_batch
        and len(entry.batch_items) > 0
        and all(it.action_type == "FAILED" for it in entry.batch_items)
    )

    card_fg, card_border = _resolve_card_colors(
        is_batch, is_failed, has_batch_errors, all_batch_failed
    )

    row_card = ctk.CTkFrame(
        parent,
        fg_color=card_fg,
        corner_radius=6,
        border_width=1,
        border_color=card_border,
    )
    row_card.grid(row=row_idx, column=0, padx=2, pady=3, sticky="ew")
    row_card.grid_columnconfigure(0, weight=1)

    header_frame = ctk.CTkFrame(row_card, fg_color="transparent")
    header_frame.grid(row=0, column=0, sticky="ew")
    header_frame.grid_columnconfigure(2, weight=1)

    if is_batch and entry.batch_items and on_toggle_expand is not None:
        expand_btn = ctk.CTkButton(
            header_frame,
            text="▾" if entry.expanded else "▸",
            width=22,
            height=22,
            font=("Consolas", 12, "bold"),
            fg_color=("gray84", "#363636"),
            hover_color="#2e7d32",
            text_color=("gray15", "white"),
            command=lambda e=entry: on_toggle_expand(e),
        )
        expand_btn.grid(row=0, column=0, padx=(5, 0), pady=4)

    symbol, badge_color = badge_map.get(entry.action_type, ("•", ("gray30", "gray70")))
    if all_batch_failed:
        badge_color = ("#c62828", "#ef5350")

    ctk.CTkLabel(
        header_frame,
        text=f"[{symbol}]",
        font=("Consolas", 12, "bold"),
        text_color=badge_color,
        width=28,
    ).grid(row=0, column=1, padx=(4, 2), pady=4)

    title_box = ctk.CTkFrame(header_frame, fg_color="transparent")
    title_box.grid(row=0, column=2, padx=4, pady=4, sticky="ew")
    if is_batch:
        title_box.grid_columnconfigure(1, weight=1)
    else:
        title_box.grid_columnconfigure(0, weight=1)

    display_path = short_path(entry.rel_path, limit=25) if is_batch else entry.rel_path
    lbl_color = (
        ("#b71c1c", "#fca5a5")
        if (is_failed or all_batch_failed)
        else (("gray55", "gray50") if entry.reverted else ("gray15", "gray90"))
    )
    title_lbl = ctk.CTkLabel(
        title_box,
        text=f"{display_path} ({entry.timestamp})",
        font=("Consolas", 11, "bold" if (is_batch or is_failed) else "normal"),
        text_color=lbl_color,
        wraplength=0 if is_batch else 240,
        justify="left",
        anchor="w",
    )
    title_lbl.grid(row=0, column=0, sticky="w" if is_batch else "ew")

    if not is_batch:
        def _sync_single_title_wrap(event, lbl=title_lbl):
            if lbl.winfo_exists():
                lbl.configure(wraplength=max(120, event.width - 6))

        title_box.bind("<Configure>", _sync_single_title_wrap, add="+")

    if is_batch and entry.batch_items:
        preview_str = build_batch_paths_preview(entry.batch_items, max_chars=26)
        default_preview_color = ("gray45", "gray60") if entry.reverted else ("gray35", "gray70")
        paths_preview_lbl = ctk.CTkLabel(
            title_box,
            text=f"• {preview_str}",
            font=("Consolas", 11),
            text_color=default_preview_color,
            anchor="w",
        )
        paths_preview_lbl.grid(row=0, column=1, padx=(6, 2), sticky="ew")

        if on_toggle_expand is not None:
            hover_fg = ("#e8f5e9", "#1b3824")
            hover_border = ("#43a047", "#4caf50")
            hover_text_color = ("#1b5e20", "#66bb6a")

            def on_hover_enter(_ev=None):
                if row_card.winfo_exists():
                    row_card.configure(fg_color=hover_fg, border_color=hover_border)
                if title_lbl.winfo_exists():
                    title_lbl.configure(text_color=hover_text_color)
                if paths_preview_lbl.winfo_exists():
                    paths_preview_lbl.configure(text_color=hover_text_color)

            def on_hover_leave(_ev=None):
                if row_card.winfo_exists():
                    row_card.configure(fg_color=card_fg, border_color=card_border)
                if title_lbl.winfo_exists():
                    title_lbl.configure(text_color=lbl_color)
                if paths_preview_lbl.winfo_exists():
                    paths_preview_lbl.configure(text_color=default_preview_color)

            for w in (title_box, title_lbl, paths_preview_lbl):
                w.configure(cursor="hand2")
                w.bind("<Button-1>", lambda _ev, e=entry: on_toggle_expand(e))
                w.bind("<Enter>", on_hover_enter)
                w.bind("<Leave>", on_hover_leave)

            attach_tooltip(title_box, lambda e=entry: build_batch_tooltip_text(e))
    elif entry.action_type in SINGLE_ACTION_LABELS:
        status_text, status_color = SINGLE_ACTION_LABELS[entry.action_type]
        ctk.CTkLabel(
            title_box,
            text=status_text,
            font=("Consolas", 10, "bold"),
            text_color=("gray50", "gray50") if (entry.reverted and not is_failed) else status_color,
            justify="left",
            anchor="w",
        ).grid(row=1, column=0, pady=(1, 0), sticky="w")

    action_col = 3
    if not is_batch:
        if on_open_in_explorer is not None:
            exp_btn = ctk.CTkButton(
                header_frame,
                text="📁",
                width=26,
                height=24,
                font=("Arial", 12),
                fg_color=("gray78", "#363636"),
                hover_color=("gray68", "#4a4a4a"),
                text_color=("gray15", "gray90"),
                command=lambda root=entry.project_root, p=entry.rel_path: on_open_in_explorer(
                    root, p
                ),
            )
            exp_btn.grid(row=0, column=action_col, padx=(2, 0), pady=4)
            attach_tooltip(exp_btn, "Показать файл в проводнике")
            action_col += 1

        if on_open_in_notepad is not None:
            note_btn = ctk.CTkButton(
                header_frame,
                text="📝",
                width=26,
                height=24,
                font=("Arial", 12),
                fg_color=("gray78", "#363636"),
                hover_color=("gray68", "#4a4a4a"),
                text_color=("gray15", "gray90"),
                command=lambda root=entry.project_root, p=entry.rel_path: on_open_in_notepad(
                    root, p
                ),
            )
            note_btn.grid(row=0, column=action_col, padx=(2, 0), pady=4)
            attach_tooltip(note_btn, "Открыть файл во встроенном блокноте")
            action_col += 1

    if entry.error_report and on_copy_error_report is not None:
        copy_err_btn = ctk.CTkButton(
            header_frame,
            text="📋",
            width=30,
            height=24,
            font=("Arial", 12, "bold"),
            fg_color="#d84315",
            hover_color="#bf360c",
            border_width=1,
            border_color="#ffab91",
            text_color="white",
        )

        def _handle_copy_err(e=entry, btn=copy_err_btn):
            on_copy_error_report(e)
            if btn.winfo_exists():
                btn.configure(text="✔", fg_color="#2e7d32", border_color="#a5d6a7")
                btn.after(
                    1500,
                    lambda: btn.configure(
                        text="📋", fg_color="#d84315", border_color="#ffab91"
                    )
                    if btn.winfo_exists()
                    else None,
                )

        copy_err_btn.configure(command=_handle_copy_err)
        copy_err_btn.grid(row=0, column=action_col, padx=(4, 0), pady=4)
        attach_tooltip(
            copy_err_btn,
            f"Скопировать список проблемных файлов для ИИ:\n\n{entry.error_report}",
        )
        action_col += 1

    if is_failed or all_batch_failed:
        ctk.CTkButton(
            header_frame,
            text="Ошибка",
            width=78,
            height=24,
            font=("Arial", 11, "bold"),
            fg_color=("#ffcdd2", "#5c1a1a"),
            text_color=("#b71c1c", "#fca5a5"),
            state="disabled",
        ).grid(row=0, column=action_col, padx=(4, 6), pady=4)
    elif entry.reverted:
        ctk.CTkButton(
            header_frame,
            text="Откачено",
            width=78,
            height=24,
            font=("Arial", 11),
            fg_color=("gray75", "#383838"),
            text_color=("gray40", "gray60"),
            state="disabled",
        ).grid(row=0, column=action_col, padx=(4, 6), pady=4)
    else:
        ctk.CTkButton(
            header_frame,
            text="↩ Откатить",
            width=78,
            height=24,
            font=("Arial", 11, "bold"),
            fg_color="#6a1b9a" if is_batch else "#e65100",
            hover_color="#4a148c" if is_batch else "#bf360c",
            text_color="white",
            command=lambda e=entry: on_revert(e),
        ).grid(row=0, column=action_col, padx=(4, 6), pady=4)

    if is_batch and entry.expanded and entry.batch_items and on_revert_batch_item is not None:
        children_box = ctk.CTkFrame(row_card, fg_color="transparent")
        children_box.grid(row=1, column=0, pady=(0, 3), sticky="ew")
        children_box.grid_columnconfigure(0, weight=1)

        total_children = len(entry.batch_items)
        for idx, item in enumerate(entry.batch_items):
            render_batch_child_row(
                container=children_box,
                row_idx=idx,
                is_last=(idx == total_children - 1),
                entry=entry,
                item_idx=idx,
                item=item,
                on_revert_item=on_revert_batch_item,
                on_open_in_explorer=on_open_in_explorer,
                on_open_in_notepad=on_open_in_notepad,
            )
