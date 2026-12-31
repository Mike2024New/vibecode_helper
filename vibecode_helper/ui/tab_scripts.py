import subprocess
import customtkinter as ctk

from .script_card import create_script_card
from .script_dialog import ScriptEditorDialog
from .scripts_executor import ScriptsExecutorMixin
from .scripts_widgets import build_scripts_tab_layout


class ScriptsTabMixin(ScriptsExecutorMixin):
    """Логика рендера и управления плашками вкладки «⁷ ⚡ Скрипты»."""

    def build_scripts_tab(self):
        self._script_process: subprocess.Popen | None = None
        self._script_running = False
        self._script_cancel_requested = False
        build_scripts_tab_layout(self)
        self.render_script_cards()

    def _update_scripts_group_controls(self):
        selected_count = sum(1 for s in getattr(self, "scripts", []) if s.get("selected", False))
        if hasattr(self, "run_scripts_group_btn") and self.run_scripts_group_btn.winfo_exists():
            self.run_scripts_group_btn.configure(
                text=f"▶ Запустить группу ({selected_count})",
                state="disabled" if self._script_running else "normal",
            )
            if selected_count > 0:
                if not self.run_scripts_group_btn.winfo_ismapped():
                    self.run_scripts_group_btn.pack(side="left", padx=(0, 4))
            else:
                if self.run_scripts_group_btn.winfo_ismapped():
                    self.run_scripts_group_btn.pack_forget()

        if hasattr(self, "clear_scripts_sel_btn") and self.clear_scripts_sel_btn.winfo_exists():
            if selected_count > 0:
                if not self.clear_scripts_sel_btn.winfo_ismapped():
                    self.clear_scripts_sel_btn.pack(side="left", padx=(0, 4))
            else:
                if self.clear_scripts_sel_btn.winfo_ismapped():
                    self.clear_scripts_sel_btn.pack_forget()

    def render_script_cards(self):
        if not hasattr(self, "scripts_scroll") or not self.scripts_scroll.winfo_exists():
            return

        for child in self.scripts_scroll.winfo_children():
            child.destroy()

        self._update_scripts_group_controls()
        scripts_list = getattr(self, "scripts", [])

        if not scripts_list:
            ctk.CTkLabel(
                self.scripts_scroll,
                text="Нет сохранённых скриптов. Нажмите «➕ Добавить», чтобы создать команду (например, Docker или билд).",
                text_color=("gray40", "gray65"),
                font=("Arial", 12),
            ).grid(row=0, column=0, pady=22)
            return

        for idx, item in enumerate(scripts_list):
            create_script_card(
                parent=self.scripts_scroll,
                row_idx=idx,
                script_item=item,
                is_busy=self._script_running,
                on_toggle_select=self.toggle_script_selected,
                on_run_single=self.start_single_script,
                on_edit=self.open_edit_script_dialog,
                on_delete=self.delete_script_item,
            )

    def toggle_script_selected(self, index: int, selected: bool):
        scripts_list = getattr(self, "scripts", [])
        if 0 <= index < len(scripts_list):
            scripts_list[index]["selected"] = selected
            self.save_presets_config()
            self._update_scripts_group_controls()

    def clear_all_script_selections(self):
        scripts_list = getattr(self, "scripts", [])
        if not any(s.get("selected", False) for s in scripts_list):
            return
        for s in scripts_list:
            s["selected"] = False
        self.save_presets_config()
        self.render_script_cards()

    def open_add_script_dialog(self):
        dlg = ScriptEditorDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            scripts_list = getattr(self, "scripts", [])
            scripts_list.append(dlg.result)
            self.scripts = scripts_list
            self.save_presets_config()
            self.render_script_cards()
            self.log(f"[СКРИПТЫ] Добавлена команда: {dlg.result['name']}")

    def open_edit_script_dialog(self, index: int):
        scripts_list = getattr(self, "scripts", [])
        if not (0 <= index < len(scripts_list)):
            return
        was_selected = bool(scripts_list[index].get("selected", False))
        dlg = ScriptEditorDialog(self, script_item=scripts_list[index])
        self.wait_window(dlg)
        if dlg.result:
            dlg.result["selected"] = was_selected
            scripts_list[index] = dlg.result
            self.save_presets_config()
            self.render_script_cards()
            self.log(f"[СКРИПТЫ] Обновлена команда: {dlg.result['name']}")

    def delete_script_item(self, index: int):
        scripts_list = getattr(self, "scripts", [])
        if not (0 <= index < len(scripts_list)):
            return
        name = scripts_list[index].get("name", "")
        scripts_list.pop(index)
        self.save_presets_config()
        self.render_script_cards()
        self.log(f"[СКРИПТЫ] Удалена команда: {name}")
