import re
import customtkinter as ctk

from ..config import is_frozen_exe
from .context_actions import (
    build_context_with_optional_prompts,
    compute_presets_stats_async,
    execute_preset_copy,
)
from .context_card import create_preset_card
from .preset_dialog import PresetEditorDialog


class ContextTabMixin:
    """Логика и интерфейс вкладки «📦 Контекст»."""

    def build_context_tab(self):
        self.tab_context.grid_columnconfigure(0, weight=1)
        self.tab_context.grid_rowconfigure(1, weight=1)

        self._stats_generation = 0
        self.preset_stat_labels: list[ctk.CTkLabel] = []

        header_row = ctk.CTkFrame(self.tab_context, fg_color="transparent")
        header_row.grid(row=0, column=0, padx=8, pady=(4, 6), sticky="ew")

        ctk.CTkLabel(
            header_row,
            text="Плашки шаблонов (выберите формат копирования):",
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

        self.include_prompts_var = ctk.BooleanVar(
            value=bool(getattr(self, "include_prompts_in_context", False))
        )
        self.include_prompts_switch = ctk.CTkSwitch(
            header_row,
            text="💬 + Промпты",
            variable=self.include_prompts_var,
            font=("Arial", 12, "bold"),
            command=self.on_toggle_include_prompts,
        )
        self.include_prompts_switch.pack(side="right", padx=(0, 14))

        self.presets_scroll = ctk.CTkScrollableFrame(
            self.tab_context,
            height=135,
            fg_color=("gray88", "#1e1e1e"),
            corner_radius=8,
        )
        self.presets_scroll.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="nsew")
        self.presets_scroll.grid_columnconfigure(0, weight=1)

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
            excl_bottom, height=32, font=("Consolas", 12)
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

    def on_toggle_include_prompts(self):
        self.include_prompts_in_context = bool(self.include_prompts_var.get())
        self.save_presets_config()
        state_lbl = "включено" if self.include_prompts_in_context else "выключено"
        self.log(f"[КОНТЕКСТ] Подмешивание активных промптов: {state_lbl}.")
        self.refresh_all_presets_stats()

    def render_preset_cards(self):
        for widget in self.presets_scroll.winfo_children():
            widget.destroy()

        self.preset_stat_labels = []
        if not self.presets:
            ctk.CTkLabel(
                self.presets_scroll,
                text="Нет шаблонов. Нажмите «➕ Добавить плашку», чтобы создать первый.",
                text_color=("gray40", "gray65"),
                font=("Arial", 13),
            ).grid(row=0, column=0, pady=25)
            return

        for idx, preset in enumerate(self.presets):
            stat_lbl = create_preset_card(
                parent=self.presets_scroll,
                row_idx=idx,
                preset=preset,
                on_analyze=self.open_preset_in_token_analyzer,
                on_copy_text=lambda p: self.copy_context_by_preset(p, as_file=False),
                on_copy_file=lambda p: self.copy_context_by_preset(p, as_file=True),
                on_edit=self.open_edit_preset_dialog,
                on_delete=self.delete_preset,
            )
            self.preset_stat_labels.append(stat_lbl)

        self.refresh_all_presets_stats()

    def _get_current_global_excludes(self) -> list[str]:
        if hasattr(self, "global_excl_entry"):
            raw = self.global_excl_entry.get()
            return [x.strip().replace("\\", "/") for x in re.split(r"[,\n;]+", raw) if x.strip()]
        return list(self.global_excludes)

    def _show_context_error(self, message: str):
        self.log(f"[КОНТЕКСТ] {message}")
        self.context_status_label.configure(
            text=f"✖ {message}", text_color=("#c62828", "#ef5350")
        )
        self.after(
            3000,
            lambda: self.context_status_label.configure(
                text="", text_color=("#2e7d32", "#81c784")
            ),
        )

    def refresh_all_presets_stats(self):
        """Запускает фоновый пересчёт статистики для всех плашек."""
        if not self.presets or not self.preset_stat_labels:
            return

        self._stats_generation += 1
        for lbl in self.preset_stat_labels:
            if lbl.winfo_exists():
                lbl.configure(text="⏳ расчёт...", text_color=("gray40", "gray65"))

        compute_presets_stats_async(
            app=self,
            presets_snapshot=[dict(p) for p in self.presets],
            excludes_snapshot=self._get_current_global_excludes(),
            generation=self._stats_generation,
        )

    def open_preset_in_token_analyzer(self, preset: dict):
        """Собирает контекст по шаблону и открывает его на вкладке «📊 Токены»."""
        self.global_excludes = self._get_current_global_excludes()
        self.save_presets_config()

        extra_ignore = self.app_dir.name if is_frozen_exe() else None
        success, result_or_err, _ = build_context_with_optional_prompts(
            project_root=self.project_root,
            preset=preset,
            global_excludes=self.global_excludes,
            extra_ignore_dir=extra_ignore,
            include_prompts=bool(getattr(self, "include_prompts_in_context", False)),
            prompts=getattr(self, "prompts", []),
        )
        if not success:
            self._show_context_error(result_or_err)
            return

        self.tabview.set("📊 Токены")
        self.load_text_to_token_analyzer(result_or_err, source_name=preset["name"])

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
        items = self._get_current_global_excludes()
        self.global_excludes = items
        self.save_presets_config()
        self.context_status_label.configure(text="✔ Исключения сохранены")
        self.after(2500, lambda: self.context_status_label.configure(text=""))
        self.log(f"[КОНТЕКСТ] Обновлён Global Excluded ({len(items)} правил)")
        self.refresh_all_presets_stats()

    def copy_context_by_preset(self, preset: dict, as_file: bool = False):
        self.global_excludes = self._get_current_global_excludes()
        self.save_presets_config()

        ok, status_short, log_msg = execute_preset_copy(self, preset, as_file)
        if not ok:
            self._show_context_error(status_short)
            return

        self.context_status_label.configure(
            text=status_short, text_color=("#2e7d32", "#81c784")
        )
        self.after(4500, lambda: self.context_status_label.configure(text=""))
        self.log(log_msg)
