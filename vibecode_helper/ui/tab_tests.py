import subprocess
import customtkinter as ctk

from .test_card import create_test_profile_card
from .test_profile_dialog import TestProfileDialog
from .tests_executor import TestsExecutorMixin
from .tests_widgets import build_tests_tab_layout


def build_default_test_profiles() -> list[dict]:
    return [
        {
            "name": "По умолчанию (авто)",
            "work_dir": ".",
            "venv_path": "",
            "pytest_args": "-v",
            "selected": False,
        }
    ]


class TestsTabMixin(TestsExecutorMixin):
    """Логика рендера и управления плашками профилей на вкладке «⁶ 🧪 Тесты»."""

    def build_tests_tab(self):
        self._test_process: subprocess.Popen | None = None
        self._test_running = False
        self._test_cancel_requested = False

        if not getattr(self, "test_profiles", None):
            self.test_profiles = build_default_test_profiles()

        build_tests_tab_layout(self)
        self.render_test_profile_cards()

    def _update_tests_group_controls(self):
        selected_count = sum(
            1 for p in getattr(self, "test_profiles", []) if p.get("selected", False)
        )
        if hasattr(self, "run_tests_group_btn") and self.run_tests_group_btn.winfo_exists():
            self.run_tests_group_btn.configure(
                text=f"▶ Запустить группу ({selected_count})",
                state="disabled" if self._test_running else "normal",
            )
            if selected_count > 0:
                if not self.run_tests_group_btn.winfo_ismapped():
                    self.run_tests_group_btn.pack(side="left", padx=(0, 4))
            else:
                if self.run_tests_group_btn.winfo_ismapped():
                    self.run_tests_group_btn.pack_forget()

        if hasattr(self, "clear_tests_sel_btn") and self.clear_tests_sel_btn.winfo_exists():
            if selected_count > 0:
                if not self.clear_tests_sel_btn.winfo_ismapped():
                    self.clear_tests_sel_btn.pack(side="left", padx=(0, 4))
            else:
                if self.clear_tests_sel_btn.winfo_ismapped():
                    self.clear_tests_sel_btn.pack_forget()

    def render_test_profile_cards(self):
        if not hasattr(self, "tests_scroll") or not self.tests_scroll.winfo_exists():
            return

        for child in self.tests_scroll.winfo_children():
            child.destroy()

        self._update_tests_group_controls()
        profiles_list = getattr(self, "test_profiles", [])

        if not profiles_list:
            ctk.CTkLabel(
                self.tests_scroll,
                text="Нет профилей тестов. Нажмите «➕ Добавить», чтобы создать набор (например, Backend / E2E).",
                text_color=("gray40", "gray65"),
                font=("Arial", 12),
            ).grid(row=0, column=0, pady=22)
            return

        for idx, item in enumerate(profiles_list):
            create_test_profile_card(
                parent=self.tests_scroll,
                row_idx=idx,
                profile=item,
                project_root=self.project_root,
                is_busy=self._test_running,
                on_toggle_select=self.toggle_test_profile_selected,
                on_run_single=self.start_single_test_profile,
                on_edit=self.open_edit_test_profile_dialog,
                on_delete=self.delete_test_profile_item,
            )

    def toggle_test_profile_selected(self, index: int, selected: bool):
        profiles_list = getattr(self, "test_profiles", [])
        if 0 <= index < len(profiles_list):
            profiles_list[index]["selected"] = selected
            self.save_presets_config()
            self._update_tests_group_controls()

    def clear_all_test_selections(self):
        profiles_list = getattr(self, "test_profiles", [])
        if not any(p.get("selected", False) for p in profiles_list):
            return
        for p in profiles_list:
            p["selected"] = False
        self.save_presets_config()
        self.render_test_profile_cards()

    def open_add_test_profile_dialog(self):
        dlg = TestProfileDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            dlg.result["selected"] = False
            profiles_list = getattr(self, "test_profiles", [])
            profiles_list.append(dlg.result)
            self.test_profiles = profiles_list
            self.save_presets_config()
            self.render_test_profile_cards()
            self.log(f"[ТЕСТЫ] Добавлен профиль тестов: {dlg.result['name']}")

    def open_edit_test_profile_dialog(self, index: int):
        profiles_list = getattr(self, "test_profiles", [])
        if not (0 <= index < len(profiles_list)):
            return
        was_selected = bool(profiles_list[index].get("selected", False))
        dlg = TestProfileDialog(self, profile=profiles_list[index])
        self.wait_window(dlg)
        if dlg.result:
            dlg.result["selected"] = was_selected
            profiles_list[index] = dlg.result
            self.save_presets_config()
            self.render_test_profile_cards()
            self.log(f"[ТЕСТЫ] Обновлён профиль тестов: {dlg.result['name']}")

    def delete_test_profile_item(self, index: int):
        profiles_list = getattr(self, "test_profiles", [])
        if not (0 <= index < len(profiles_list)):
            return
        name = profiles_list[index].get("name", "")
        profiles_list.pop(index)
        self.save_presets_config()
        self.render_test_profile_cards()
        self.log(f"[ТЕСТЫ] Удалён профиль тестов: {name}")
