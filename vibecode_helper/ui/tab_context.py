import re
import customtkinter as ctk

from ..config import is_frozen_exe
from .context_actions import (
    build_context_with_optional_prompts,
    compute_presets_stats_async,
    execute_group_copy,
    execute_preset_copy,
)
from .context_card import create_preset_card
from .context_widgets import build_context_tab_layout
from .preset_dialog import PresetEditorDialog
from .specific_files_dialog import SpecificFilesDialog


class ContextTabMixin:
    """Логика и обработчики вкладки «📦 Контекст»."""

    def build_context_tab(self):
        self._stats_generation = 0
        self._stats_debounce_after_id = None
        self.preset_stat_labels: list[ctk.CTkLabel] = []
        build_context_tab_layout(self)
        self.render_preset_cards()

    def _update_group_buttons_counter(self):
        selected_count = sum(1 for p in self.presets if p.get("selected", False))
        self.group_copy_text_btn.configure(text=f"📋 Текст ({selected_count})")
        self.group_copy_file_btn.configure(text=f"📄 Файл ({selected_count})")

    def toggle_preset_selected(self, index: int, selected: bool):
        self.presets[index]["selected"] = selected
        self.save_presets_config()
        self._update_group_buttons_counter()
        self.refresh_all_presets_stats(debounced=True)

    def on_toggle_include_prompts(self):
        self.include_prompts_in_context = bool(self.include_prompts_var.get())
        self.save_presets_config()
        state_lbl = "включено" if self.include_prompts_in_context else "выключено"
        self.log(f"[КОНТЕКСТ] Подмешивание активных промптов: {state_lbl}.")
        self.refresh_all_presets_stats(debounced=True)

    def open_specific_files_dialog(self):
        """Открывает модальное окно для парсинга и копирования конкретных файлов."""
        dlg = SpecificFilesDialog(self)
        self.wait_window(dlg)

    def render_preset_cards(self):
        for widget in self.presets_scroll.winfo_children():
            widget.destroy()

        self.preset_stat_labels = []
        self._update_group_buttons_counter()

        if not self.presets:
            ctk.CTkLabel(
                self.presets_scroll,
                text="Нет шаблонов. Нажмите «➕ Добавить», чтобы создать первый.",
                text_color=("gray40", "gray65"),
                font=("Arial", 13),
            ).grid(row=0, column=0, pady=25)
            self.group_sum_label.configure(
                text="Группа не выбрана (отметьте плашки галочкой)",
                text_color=("gray40", "gray65"),
            )
            return

        for idx, preset in enumerate(self.presets):
            stat_lbl = create_preset_card(
                parent=self.presets_scroll,
                row_idx=idx,
                preset=preset,
                on_toggle_select=self.toggle_preset_selected,
                on_analyze=self.open_preset_in_token_analyzer,
                on_copy_text=lambda p: self.copy_context_by_preset(p, as_file=False),
                on_copy_file=lambda p: self.copy_context_by_preset(p, as_file=True),
                on_edit=self.open_edit_preset_dialog,
                on_delete=self.delete_preset,
            )
            self.preset_stat_labels.append(stat_lbl)

        self.refresh_all_presets_stats(debounced=False)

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

    def refresh_all_presets_stats(self, debounced: bool = False):
        """Запускает фоновый пересчёт статистики для всех плашек и суммы выбранных."""
        if not self.presets or not self.preset_stat_labels:
            return

        if getattr(self, "_stats_debounce_after_id", None) is not None:
            self.after_cancel(self._stats_debounce_after_id)
            self._stats_debounce_after_id = None

        self._stats_generation += 1
        for lbl in self.preset_stat_labels:
            if lbl.winfo_exists():
                lbl.configure(text="⏳ расчёт...", text_color=("gray40", "gray65"))

        if any(p.get("selected", False) for p in self.presets):
            self.group_sum_label.configure(
                text="⏳ расчёт суммы группы...", text_color=("gray40", "gray65")
            )
        else:
            self.group_sum_label.configure(
                text="Группа не выбрана (отметьте плашки галочкой)",
                text_color=("gray40", "gray65"),
            )

        if debounced:
            gen = self._stats_generation
            self._stats_debounce_after_id = self.after(
                120, lambda: self._dispatch_stats_worker(gen)
            )
        else:
            self._dispatch_stats_worker(self._stats_generation)

    def _dispatch_stats_worker(self, generation: int):
        self._stats_debounce_after_id = None
        if getattr(self, "_is_closing", False) or generation != self._stats_generation:
            return
        compute_presets_stats_async(
            app=self,
            presets_snapshot=[dict(p) for p in self.presets],
            excludes_snapshot=self._get_current_global_excludes(),
            generation=generation,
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
            dlg.result["selected"] = False
            self.presets.append(dlg.result)
            self.save_presets_config()
            self.render_preset_cards()
            self.log(f"[КОНТЕКСТ] Добавлена плашка: {dlg.result['name']}")

    def open_edit_preset_dialog(self, index: int):
        was_selected = bool(self.presets[index].get("selected", False))
        dlg = PresetEditorDialog(self, preset=self.presets[index])
        self.wait_window(dlg)
        if dlg.result:
            dlg.result["selected"] = was_selected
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
        self.refresh_all_presets_stats(debounced=False)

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

    def copy_selected_group(self, as_file: bool = False):
        self.global_excludes = self._get_current_global_excludes()
        self.save_presets_config()

        selected_presets = [p for p in self.presets if p.get("selected", False)]
        ok, status_short, log_msg = execute_group_copy(self, selected_presets, as_file)
        if not ok:
            self._show_context_error(status_short)
            return

        self.context_status_label.configure(
            text=status_short, text_color=("#2e7d32", "#81c784")
        )
        self.after(4500, lambda: self.context_status_label.configure(text=""))
        self.log(log_msg)
