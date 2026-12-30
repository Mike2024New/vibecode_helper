import customtkinter as ctk

class PresetGroupInfoDialog(ctk.CTkToplevel):
    """Модальное окно просмотра состава сохранённой группы-тега шаблонов (по ПКМ)."""

    def __init__(self, parent, group_idx: int, group: dict):
        super().__init__(parent)
        self.parent_app = parent
        self.group_idx = group_idx

        group_name = group.get("name", "Группа")
        member_names: list[str] = list(group.get("preset_names", []))

        self.title(f"Состав группы «{group_name}»")
        self.geometry("460x340")
        self.minsize(400, 260)

        if getattr(parent, "is_pinned", False):
            self.attributes("-topmost", True)

        self.transient(parent)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self,
            text=f"🏷 Группа «{group_name}» ({len(member_names)} плашек):",
            font=("Arial", 13, "bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=16, pady=(12, 6), sticky="ew")

        scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=("gray88", "#1e1e1e"),
            corner_radius=8,
        )
        scroll.grid(row=1, column=0, padx=16, pady=(0, 10), sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)

        presets_by_name = {
            p.get("name"): p for p in getattr(parent, "presets", []) if p.get("name")
        }

        if not member_names:
            ctk.CTkLabel(
                scroll,
                text="В этой группе пока нет плашек.",
                font=("Arial", 12),
                text_color=("gray40", "gray65"),
            ).grid(row=0, column=0, pady=20)
        else:
            for row_i, m_name in enumerate(member_names):
                preset_obj = presets_by_name.get(m_name)
                exists = preset_obj is not None

                row_card = ctk.CTkFrame(
                    scroll,
                    fg_color=("gray95", "#2b2b2b") if exists else ("#ffebee", "#3b1d1d"),
                    corner_radius=6,
                    border_width=1,
                    border_color=("gray75", "#3d3d3d") if exists else ("#ef9a9a", "#7f1d1d"),
                )
                row_card.grid(row=row_i, column=0, padx=4, pady=3, sticky="ew")

                if exists:
                    mode_lbl = "ТОЛЬКО" if preset_obj.get("include_only") else "КРОМЕ"
                    start_lbl = preset_obj.get("start_path", ".")
                    pats = (preset_obj.get("patterns") or "").replace("\n", ", ").strip() or "—"
                    detail = f"Папка: {start_lbl} | {mode_lbl}: {pats}"
                    title_text = f"✔  {m_name}"
                    title_color = ("gray15", "gray92")
                else:
                    detail = "Шаблон с таким именем не найден (возможно, был удалён)"
                    title_text = f"⚠  {m_name}"
                    title_color = ("#c62828", "#fca5a5")

                ctk.CTkLabel(
                    row_card,
                    text=title_text,
                    font=("Consolas", 12, "bold"),
                    text_color=title_color,
                    anchor="w",
                ).pack(anchor="w", padx=10, pady=(5, 0))

                ctk.CTkLabel(
                    row_card,
                    text=detail,
                    font=("Consolas", 10),
                    text_color=("gray35", "gray70"),
                    wraplength=390,
                    justify="left",
                    anchor="w",
                ).pack(anchor="w", padx=10, pady=(0, 5))

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=2, column=0, padx=16, pady=(0, 14), sticky="ew")

        ctk.CTkButton(
            btn_row,
            text="✔ Выделить плашки",
            width=155,
            height=32,
            font=("Arial", 12, "bold"),
            fg_color="#1565C0",
            hover_color="#0D47A1",
            command=self._apply_and_close,
        ).pack(side="left")

        ctk.CTkButton(
            btn_row,
            text="Закрыть",
            width=95,
            height=32,
            font=("Arial", 12),
            fg_color=("gray75", "#3a3a3a"),
            hover_color=("gray65", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.destroy,
        ).pack(side="right")

    def _apply_and_close(self):
        self.destroy()
        if hasattr(self.parent_app, "apply_preset_group_tag"):
            self.parent_app.apply_preset_group_tag(self.group_idx)
