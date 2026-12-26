import re
import customtkinter as ctk
from loguru import logger

from ..config import is_frozen_exe
from ..context_builder import generate_context_payload
from .preset_dialog import PresetEditorDialog


class ContextTabMixin:
    """Логика и интерфейс вкладки «📦 Контекст»."""

    def build_context_tab(self):
        self.tab_context.grid_columnconfigure(0, weight=1)
        self.tab_context.grid_rowconfigure(1, weight=1)

        header_row = ctk.CTkFrame(self.tab_context, fg_color="transparent")
        header_row.grid(row=0, column=0, padx=8, pady=(4, 6), sticky="ew")

        ctk.CTkLabel(
            header_row,
            text="Плашки шаблонов (1 клик → дерево + код в буфере):",
            font=("Arial", 13, "bold"),
        ).pack(side="left")

        ctk.CTkButton(
            header_row,
            text="➕ Добавить плашку",
            width=155,
            height=30,
            font=("Arial", 13, "bold"),
            fg_color="#2e7d32",
            hover_color="#1b5e20",
            command=self.open_add_preset_dialog,
        ).pack(side="right")

        self.presets_scroll = ctk.CTkScrollableFrame(
            self.tab_context,
            height=135,
            fg_color=("gray88", "#1e1e1e"),
            corner_radius=8,
        )
        self.presets_scroll.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="nsew")
        self.presets_scroll.grid_columnconfigure((0, 1), weight=1)

        self.render_preset_cards()

        excl_frame = ctk.CTkFrame(
            self.tab_context, fg_color=("gray84", "#242424"), corner_radius=8
        )
        excl_frame.grid(row=2, column=0, padx=8, pady=(0, 6), sticky="ew")
        excl_frame.grid_columnconfigure(0, weight=1)

        excl_top = ctk.CTkFrame(excl_frame, fg_color="transparent")
        excl_top.grid(row=0, column=0, padx=10, pady=(6, 2), sticky="ew")

        ctk.CTkLabel(
            excl_top,
            text="Global Excluded (всегда скрыты в дереве и исключены из кода):",
            font=("Arial", 12, "bold"),
            text_color=("#e65100", "#ffb74d"),
        ).pack(side="left")

        self.context_status_label = ctk.CTkLabel(
            excl_top,
            text="",
            font=("Consolas", 12, "bold"),
            text_color=("#2e7d32", "#81c784"),
        )
        self.context_status_label.pack(side="right")

        excl_bottom = ctk.CTkFrame(excl_frame, fg_color="transparent")
        excl_bottom.grid(row=1, column=0, padx=10, pady=(2, 8), sticky="ew")
        excl_bottom.grid_columnconfigure(0, weight=1)

        self.global_excl_entry = ctk.CTkEntry(
            excl_bottom,
            height=32,
            font=("Consolas", 12),
        )
        self.global_excl_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")
        self.global_excl_entry.insert(0, ", ".join(self.global_excludes))

        ctk.CTkButton(
            excl_bottom,
            text="Сохранить",
            width=95,
            height=32,
            font=("Arial", 12, "bold"),
            command=self.save_global_excludes_from_ui,
        ).grid(row=0, column=1)

    def render_preset_cards(self):
        for widget in self.presets_scroll.winfo_children():
            widget.destroy()

        if not self.presets:
            ctk.CTkLabel(
                self.presets_scroll,
                text="Нет шаблонов. Нажмите «➕ Добавить плашку», чтобы создать первый.",
                text_color=("gray40", "gray65"),
                font=("Arial", 13),
            ).grid(row=0, column=0, columnspan=2, pady=25)
            return

        for idx, preset in enumerate(self.presets):
            row = idx // 2
            col = idx % 2

            card = ctk.CTkFrame(
                self.presets_scroll,
                fg_color=("gray95", "#2b2b2b"),
                corner_radius=8,
                border_width=1,
                border_color=("gray75", "#3d3d3d"),
            )
            card.grid(row=row, column=col, padx=5, pady=5, sticky="ew")
            card.grid_columnconfigure(0, weight=1)

            mode_badge = "ТОЛЬКО" if preset.get("include_only") else "КРОМЕ"
            start_lbl = preset.get("start_path", ".")
            patterns_preview = preset.get("patterns", "").replace("\n", ", ")
            if len(patterns_preview) > 26:
                patterns_preview = patterns_preview[:23] + "..."

            ctk.CTkButton(
                card,
                text=f"📋 {preset['name']}",
                anchor="w",
                height=34,
                font=("Consolas", 14, "bold"),
                fg_color="#1565C0",
                hover_color="#0D47A1",
                command=lambda p=preset: self.copy_context_by_preset(p),
            ).grid(row=0, column=0, padx=(6, 4), pady=(6, 2), sticky="ew")

            ctk.CTkButton(
                card,
                text="✎",
                width=30,
                height=34,
                font=("Arial", 14),
                fg_color=("gray78", "#3a3a3a"),
                hover_color=("gray68", "#505050"),
                text_color=("gray10", "white"),
                command=lambda i=idx: self.open_edit_preset_dialog(i),
            ).grid(row=0, column=1, padx=2, pady=(6, 2))

            ctk.CTkButton(
                card,
                text="✕",
                width=30,
                height=34,
                font=("Arial", 13, "bold"),
                fg_color="#8e2424",
                hover_color="#b71c1c",
                command=lambda i=idx: self.delete_preset(i),
            ).grid(row=0, column=2, padx=(2, 6), pady=(6, 2))

            sub_text = f"Папка: {start_lbl} | {mode_badge}: {patterns_preview or '—'}"
            ctk.CTkLabel(
                card,
                text=sub_text,
                font=("Consolas", 11),
                text_color=("gray35", "gray70"),
                anchor="w",
            ).grid(row=1, column=0, columnspan=3, padx=10, pady=(0, 6), sticky="ew")

    def open_add_preset_dialog(self):
        dlg = PresetEditorDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            self.presets.append(dlg.result)
            self.save_presets_config()
            self.render_preset_cards()
            self.log(f"[КОНТЕКСТ] Добавлена плашка: {dlg.result['name']}")

    def open_edit_preset_dialog(self, index: int):
        dlg = PresetEditorDialog(self, preset=self.presets[index])
        self.wait_window(dlg)
        if dlg.result:
            self.presets[index] = dlg.result
            self.save_presets_config()
            self.render_preset_cards()
            self.log(f"[КОНТЕКСТ] Обновлена плашка: {dlg.result['name']}")

    def delete_preset(self, index: int):
        name = self.presets[index]["name"]
        self.presets.pop(index)
        self.save_presets_config()
        self.render_preset_cards()
        self.log(f"[КОНТЕКСТ] Удалена плашка: {name}")

    def save_global_excludes_from_ui(self):
        raw = self.global_excl_entry.get()
        items = [x.strip() for x in re.split(r"[,\n;]+", raw) if x.strip()]
        self.global_excludes = items
        self.save_presets_config()
        self.context_status_label.configure(text="✔ Исключения сохранены")
        self.after(2500, lambda: self.context_status_label.configure(text=""))
        self.log(f"[КОНТЕКСТ] Обновлён Global Excluded ({len(items)} правил)")

    def copy_context_by_preset(self, preset: dict):
        raw_global = self.global_excl_entry.get()
        self.global_excludes = [
            x.strip().replace("\\", "/")
            for x in re.split(r"[,\n;]+", raw_global)
            if x.strip()
        ]
        self.save_presets_config()

        extra_ignore = self.app_dir.name if is_frozen_exe() else None
        success, result_or_err, stats = generate_context_payload(
            project_root=self.project_root,
            preset=preset,
            global_excludes=self.global_excludes,
            extra_ignore_dir=extra_ignore,
        )

        if not success:
            self.log(f"[КОНТЕКСТ] {result_or_err}")
            self.context_status_label.configure(
                text=f"✖ {result_or_err}", text_color=("#c62828", "#ef5350")
            )
            self.after(
                3000,
                lambda: self.context_status_label.configure(
                    text="", text_color=("#2e7d32", "#81c784")
                ),
            )
            return

        self.clipboard_clear()
        self.clipboard_append(result_or_err)
        self.update()

        status_short = f"✔ Скопировано: {stats['files']} ф. (~{stats['tokens']} ток.)"
        self.context_status_label.configure(
            text=status_short, text_color=("#2e7d32", "#81c784")
        )
        self.after(4000, lambda: self.context_status_label.configure(text=""))

        log_msg = (
            f"[КОНТЕКСТ] «{preset['name']}» -> в буфере: {stats['files']} файлов, "
            f"{stats['lines']} строк (~{stats['tokens']} токенов)"
        )
        self.log(log_msg)
        logger.info(
            f"CONTEXT_COPIED | preset='{preset['name']}' | files={stats['files']} | "
            f"lines={stats['lines']} | chars={stats['chars']}"
        )
