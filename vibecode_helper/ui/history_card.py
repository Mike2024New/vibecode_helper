from typing import Callable
import customtkinter as ctk
from ..history import HistoryEntry


def create_history_row(
    parent,
    row_idx: int,
    entry: HistoryEntry,
    on_revert: Callable[[HistoryEntry], None],
):
    """Создаёт одну компактную карточку операции (одиночной или пакетной) в списке истории."""
    badge_map = {
        "CREATED": ("+", ("#2e7d32", "#81c784")),
        "UPDATED": ("~", ("#1565c0", "#64b5f6")),
        "DELETED": ("-", ("#c62828", "#ef5350")),
        "BATCH": ("📦", ("#6a1b9a", "#ce93d8")),
    }

    is_batch = entry.action_type == "BATCH"

    row_card = ctk.CTkFrame(
        parent,
        fg_color=("gray95", "#2a2a2a"),
        corner_radius=6,
        border_width=1,
        border_color=("#ce93d8", "#4a2c5a") if is_batch else ("gray78", "#3a3a3a"),
    )
    row_card.grid(row=row_idx, column=0, padx=2, pady=3, sticky="ew")
    row_card.grid_columnconfigure(1, weight=1)

    symbol, badge_color = badge_map.get(entry.action_type, ("•", ("gray30", "gray70")))

    ctk.CTkLabel(
        row_card,
        text=f"[{symbol}]",
        font=("Consolas", 12, "bold"),
        text_color=badge_color,
        width=30,
    ).grid(row=0, column=0, padx=(6, 2), pady=4)

    display_path = entry.rel_path
    if len(display_path) > 28:
        display_path = "..." + display_path[-25:]

    lbl_color = ("gray55", "gray50") if entry.reverted else ("gray15", "gray90")
    ctk.CTkLabel(
        row_card,
        text=f"{display_path} ({entry.timestamp})",
        font=("Consolas", 11, "bold" if is_batch else "normal"),
        text_color=lbl_color,
        anchor="w",
    ).grid(row=0, column=1, padx=4, pady=4, sticky="ew")

    if entry.reverted:
        ctk.CTkButton(
            row_card,
            text="Откачено",
            width=78,
            height=24,
            font=("Arial", 11),
            fg_color=("gray75", "#383838"),
            text_color=("gray40", "gray60"),
            state="disabled",
        ).grid(row=0, column=2, padx=(4, 6), pady=4)
    else:
        ctk.CTkButton(
            row_card,
            text="↩ Откатить",
            width=78,
            height=24,
            font=("Arial", 11, "bold"),
            fg_color="#6a1b9a" if is_batch else "#e65100",
            hover_color="#4a148c" if is_batch else "#bf360c",
            text_color="white",
            command=lambda e=entry: on_revert(e),
        ).grid(row=0, column=2, padx=(4, 6), pady=4)
