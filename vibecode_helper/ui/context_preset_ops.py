import re

from ..config import is_frozen_exe
from .context_actions import (
    build_context_with_optional_prompts,
    execute_group_copy,
    execute_preset_copy,
)
from .hotkey_bindings import TAB_TOKENS
from .preset_dialog import PresetEditorDialog
from .specific_files_dialog import SpecificFilesDialog


class ContextPresetOpsMixin:
    """Операции CRUD, исключения и копирование для вкладки «📦 Контекст»."""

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

    def open_specific_files_dialog(self):
        """Открывает модальное окно для парсинга и копирования конкретных файлов."""
        dlg = SpecificFilesDialog(self)
        self.wait_window(dlg)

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

        self.tabview.set(TAB_TOKENS)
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
