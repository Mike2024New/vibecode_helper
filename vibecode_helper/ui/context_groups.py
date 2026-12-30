from tkinter import messagebox
import customtkinter as ctk

from .group_info_dialog import PresetGroupInfoDialog
from .tooltips import attach_tooltip


class ContextGroupTagsMixin:
    """Управление сохранёнными группами-тегами плашек на вкладке «📦 Контекст»."""

    def open_save_preset_group_dialog(self):
        selected_names = [
            p["name"] for p in self.presets if p.get("selected", False) and p.get("name")
        ]
        if not selected_names:
            return

        if getattr(self, "is_pinned", False):
            self.attributes("-topmost", False)

        dialog = ctk.CTkInputDialog(
            text=f"Введите название группы-тега ({len(selected_names)} плашек):",
            title="Новая группа шаблонов",
        )
        raw_name = dialog.get_input()

        if getattr(self, "is_pinned", False):
            self.attributes("-topmost", True)

        group_name = (raw_name or "").strip()
        if not group_name:
            return

        groups = getattr(self, "preset_groups", [])
        existing = next(
            (g for g in groups if g.get("name", "").lower() == group_name.lower()), None
        )
        if existing is not None:
            existing["name"] = group_name
            existing["preset_names"] = list(selected_names)
        else:
            groups.append({"name": group_name, "preset_names": list(selected_names)})
        self.preset_groups = groups

        self.save_presets_config()
        self.render_preset_group_tags()
        self.log(f"[КОНТЕКСТ] Сохранена группа-тег «{group_name}» ({len(selected_names)} шт.).")

    def apply_preset_group_tag(self, group_idx: int):
        groups = getattr(self, "preset_groups", [])
        if not (0 <= group_idx < len(groups)):
            return

        group = groups[group_idx]
        target_names = set(group.get("preset_names", []))
        current_selected = {p["name"] for p in self.presets if p.get("selected", False)}

        should_clear = bool(target_names) and current_selected == target_names

        for preset in self.presets:
            preset["selected"] = False if should_clear else (preset.get("name") in target_names)

        self.save_presets_config()
        self.render_preset_cards()
        if should_clear:
            self.log(f"[КОНТЕКСТ] Снято выделение группы «{group['name']}».")
        else:
            self.log(f"[КОНТЕКСТ] Активирована группа-тег «{group['name']}».")

    def delete_preset_group_tag(self, group_idx: int):
        groups = getattr(self, "preset_groups", [])
        if not (0 <= group_idx < len(groups)):
            return

        group_name = groups[group_idx].get("name", "")
        if getattr(self, "is_pinned", False):
            self.attributes("-topmost", False)

        confirm = messagebox.askyesno(
            title="Удаление группы",
            message=f"Удалить сохранённую группу-тег «{group_name}»?",
            icon="warning",
            parent=self,
        )

        if getattr(self, "is_pinned", False):
            self.attributes("-topmost", True)

        if not confirm:
            return

        groups.pop(group_idx)
        self.preset_groups = groups
        self.save_presets_config()
        self.render_preset_group_tags()
        self.log(f"[КОНТЕКСТ] Удалена группа-тег «{group_name}».")

    def open_preset_group_info_dialog(self, group_idx: int):
        groups = getattr(self, "preset_groups", [])
        if not (0 <= group_idx < len(groups)):
            return
        dlg = PresetGroupInfoDialog(self, group_idx, groups[group_idx])
        self.wait_window(dlg)

    def render_preset_group_tags(self):
        if not hasattr(self, "group_tags_container") or not self.group_tags_container.winfo_exists():
            return

        for child in self.group_tags_container.winfo_children():
            child.destroy()

        groups = getattr(self, "preset_groups", [])
        if not groups:
            self.group_tags_container.grid_remove()
            return

        self.group_tags_container.grid()
        current_selected = {p["name"] for p in self.presets if p.get("selected", False)}

        col_idx = 0
        row_idx = 0
        max_cols = 4

        for idx, grp in enumerate(groups):
            grp_name = grp.get("name", "Группа")
            grp_members = grp.get("preset_names", [])
            is_active = bool(grp_members) and set(grp_members) == current_selected

            chip = ctk.CTkFrame(
                self.group_tags_container,
                fg_color=("#1565C0", "#1e3a5f") if is_active else ("gray80", "#2d3540"),
                corner_radius=12,
                border_width=1,
                border_color=("#0D47A1", "#64b5f6") if is_active else ("gray68", "#455262"),
            )
            chip.grid(row=row_idx, column=col_idx, padx=(0, 6), pady=2, sticky="w")

            apply_btn = ctk.CTkButton(
                chip,
                text=f"🏷 {grp_name}",
                width=24,
                height=22,
                font=("Consolas", 11, "bold"),
                fg_color="transparent",
                hover_color=("#1976D2", "#2b4c77"),
                text_color="white" if is_active else ("gray15", "gray90"),
                command=lambda i=idx: self.apply_preset_group_tag(i),
            )
            apply_btn.pack(side="left", padx=(6, 2), pady=1)
            for right_btn_seq in ("<Button-3>", "<Button-2>"):
                chip.bind(
                    right_btn_seq,
                    lambda _e, i=idx: self.open_preset_group_info_dialog(i),
                )
                apply_btn.bind(
                    right_btn_seq,
                    lambda _e, i=idx: self.open_preset_group_info_dialog(i),
                )
            members_preview = ", ".join(grp_members) if grp_members else "пусто"
            attach_tooltip(
                apply_btn,
                f"ЛКМ — выделить плашки группы «{grp_name}»\nПКМ — открыть состав группы:\n{members_preview}",
            )

            del_btn = ctk.CTkButton(
                chip,
                text="✕",
                width=18,
                height=18,
                font=("Arial", 10, "bold"),
                fg_color="transparent",
                hover_color="#b71c1c",
                text_color="#ffab91" if is_active else ("gray35", "gray70"),
                command=lambda i=idx: self.delete_preset_group_tag(i),
            )
            del_btn.pack(side="left", padx=(0, 5), pady=1)
            attach_tooltip(del_btn, f"Удалить группу «{grp_name}»")

            col_idx += 1
            if col_idx >= max_cols:
                col_idx = 0
                row_idx += 1
