import subprocess
import threading
from tkinter import messagebox

from ..clipboard_files import copy_text_as_file_to_clipboard
from ..test_runner import detect_project_test_command, spawn_test_process
from ..token_estimator import estimate_tokens_smart, format_number_spaced
from .test_profile_dialog import TestProfileDialog
from .tests_widgets import build_tests_tab_layout

DEFAULT_AUTO_PROFILE_LABEL = "По умолчанию (авто)"


class TestsTabMixin:
    """Логика и обработчики вкладки «⁶ 🧪 Тесты» (профили .venv, живой стриминг pytest)."""

    def build_tests_tab(self):
        self._test_process: subprocess.Popen | None = None
        self._test_running = False
        self._current_test_work_dir = "."
        build_tests_tab_layout(self)
        self._sync_test_profiles_dropdown()

    def _get_selected_custom_test_profile(self) -> dict | None:
        profiles = getattr(self, "test_profiles", [])
        active_name = getattr(self, "active_test_profile", "")
        if not active_name or active_name == DEFAULT_AUTO_PROFILE_LABEL:
            return None
        return next((p for p in profiles if p.get("name") == active_name), None)

    def _sync_test_profiles_dropdown(self):
        profiles = getattr(self, "test_profiles", [])
        choices = [DEFAULT_AUTO_PROFILE_LABEL] + [p["name"] for p in profiles if p.get("name")]
        active = getattr(self, "active_test_profile", "")
        if active not in choices:
            active = DEFAULT_AUTO_PROFILE_LABEL
            self.active_test_profile = ""

        if hasattr(self, "test_profile_menu") and self.test_profile_menu.winfo_exists():
            self.test_profile_menu.configure(values=choices)
            self.test_profile_menu.set(active)

        is_custom = active != DEFAULT_AUTO_PROFILE_LABEL
        for btn_attr in ("edit_test_prof_btn", "del_test_prof_btn"):
            btn = getattr(self, btn_attr, None)
            if btn is not None and btn.winfo_exists():
                btn.configure(state="normal" if is_custom else "disabled")

        self.refresh_detected_test_command()

    def on_test_profile_selected(self, choice: str):
        self.active_test_profile = "" if choice == DEFAULT_AUTO_PROFILE_LABEL else choice
        self.save_presets_config()
        self._sync_test_profiles_dropdown()

    def open_add_test_profile_dialog(self):
        dlg = TestProfileDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            profiles = getattr(self, "test_profiles", [])
            profiles = [p for p in profiles if p.get("name") != dlg.result["name"]]
            profiles.append(dlg.result)
            self.test_profiles = profiles
            self.active_test_profile = dlg.result["name"]
            self.save_presets_config()
            self._sync_test_profiles_dropdown()
            self.log(f"[ТЕСТЫ] Добавлен профиль тестов: {dlg.result['name']}")

    def open_edit_test_profile_dialog(self):
        current_prof = self._get_selected_custom_test_profile()
        if not current_prof:
            return
        old_name = current_prof["name"]
        dlg = TestProfileDialog(self, profile=current_prof)
        self.wait_window(dlg)
        if dlg.result:
            profiles = getattr(self, "test_profiles", [])
            for idx, item in enumerate(profiles):
                if item.get("name") == old_name:
                    profiles[idx] = dlg.result
                    break
            self.test_profiles = profiles
            self.active_test_profile = dlg.result["name"]
            self.save_presets_config()
            self._sync_test_profiles_dropdown()
            self.log(f"[ТЕСТЫ] Обновлён профиль тестов: {dlg.result['name']}")

    def delete_current_test_profile(self):
        current_prof = self._get_selected_custom_test_profile()
        if not current_prof:
            return
        name = current_prof["name"]
        if getattr(self, "is_pinned", False):
            self.attributes("-topmost", False)
        ok = messagebox.askyesno(
            title="Удаление профиля тестов",
            message=f"Удалить профиль тестов «{name}»?",
            icon="warning",
            parent=self,
        )
        if getattr(self, "is_pinned", False):
            self.attributes("-topmost", True)
        if not ok:
            return

        self.test_profiles = [p for p in self.test_profiles if p.get("name") != name]
        self.active_test_profile = ""
        self.save_presets_config()
        self._sync_test_profiles_dropdown()
        self.log(f"[ТЕСТЫ] Удалён профиль тестов: {name}")

    def refresh_detected_test_command(self):
        prof = self._get_selected_custom_test_profile()
        if prof is not None:
            work_dir = prof.get("work_dir", ".")
            venv_path = prof.get("venv_path", "")
            pytest_args = prof.get("pytest_args", "-v")
        else:
            work_dir = "."
            venv_path = ""
            pytest_args = "-v"

        self._current_test_work_dir = work_dir
        cmd_str, source_hint = detect_project_test_command(
            self.project_root,
            work_dir=work_dir,
            venv_path=venv_path,
            pytest_args=pytest_args,
        )
        if hasattr(self, "test_cmd_entry") and self.test_cmd_entry.winfo_exists():
            self.test_cmd_entry.delete(0, "end")
            self.test_cmd_entry.insert(0, cmd_str)
        if hasattr(self, "test_env_badge") and self.test_env_badge.winfo_exists():
            cwd_note = f" | папка: {work_dir}" if work_dir and work_dir != "." else ""
            self.test_env_badge.configure(text=f"{source_hint}{cwd_note}")

    def _append_test_line(self, line: str):
        if getattr(self, "_is_closing", False) or not self.test_output_box.winfo_exists():
            return

        tag = None
        if " PASSED" in line or " passed" in line:
            tag = "pass_line"
        elif " FAILED" in line or " ERROR" in line or "failed" in line or "Traceback" in line:
            tag = "fail_line"
        elif line.startswith("=") or line.startswith("_"):
            tag = "header_line"

        self.test_output_box.configure(state="normal")
        if tag:
            self.test_output_box.insert("end", line, tag)
        else:
            self.test_output_box.insert("end", line)
        self.test_output_box.see("end")
        self.test_output_box.configure(state="disabled")

    def clear_test_output(self):
        if self._test_running:
            return
        self.test_output_box.configure(state="normal")
        self.test_output_box.delete("1.0", "end")
        self.test_output_box.configure(state="disabled")
        self.test_status_label.configure(
            text="Терминал очищен", text_color=("gray35", "gray70")
        )

    def start_tests_run(self):
        if self._test_running:
            return

        cmd_str = self.test_cmd_entry.get().strip()
        if not cmd_str:
            self.test_status_label.configure(
                text="⚠ Укажите команду запуска тестов", text_color=("#c62828", "#ef5350")
            )
            return

        self.test_output_box.configure(state="normal")
        self.test_output_box.delete("1.0", "end")
        self.test_output_box.insert("1.0", f"$ {cmd_str}\n\n", "header_line")
        self.test_output_box.configure(state="disabled")

        work_dir = getattr(self, "_current_test_work_dir", ".")
        try:
            proc = spawn_test_process(cmd_str, self.project_root, work_dir=work_dir)
        except Exception as e:
            self._append_test_line(f"[ОШИБКА ЗАПУСКА] {e}\n")
            self.test_status_label.configure(
                text=f"✖ Ошибка запуска: {e}", text_color=("#c62828", "#ef5350")
            )
            return

        self._test_process = proc
        self._test_running = True
        self.run_tests_btn.configure(state="disabled")
        self.stop_tests_btn.configure(state="normal")
        self.test_status_label.configure(
            text="⏳ Выполняются тесты (живой поток)...",
            text_color=("#1565C0", "#64b5f6"),
        )
        self.log(f"[ТЕСТЫ] Запуск: {cmd_str}")

        def _stream_worker():
            exit_code = -1
            try:
                assert proc.stdout is not None
                for raw_line in proc.stdout:
                    if getattr(self, "_is_closing", False):
                        break
                    self.after(0, lambda ln=raw_line: self._append_test_line(ln))
                exit_code = proc.wait()
            except Exception as exc:
                self.after(0, lambda m=f"\n[ОШИБКА ПОТОКА] {exc}\n": self._append_test_line(m))
            finally:
                self.after(0, lambda code=exit_code: self._on_tests_finished(code))

        threading.Thread(target=_stream_worker, daemon=True).start()

    def _on_tests_finished(self, exit_code: int):
        self._test_running = False
        self._test_process = None
        if getattr(self, "_is_closing", False):
            return

        if self.run_tests_btn.winfo_exists():
            self.run_tests_btn.configure(state="normal")
        if self.stop_tests_btn.winfo_exists():
            self.stop_tests_btn.configure(state="disabled")

        if exit_code == 0:
            self.test_status_label.configure(
                text="✔ Все тесты успешно пройдены (код 0)",
                text_color=("#2e7d32", "#81c784"),
            )
            self.log("[ТЕСТЫ] Успешно завершены (код 0).")
        else:
            self.test_status_label.configure(
                text=f"✖ Тесты завершились с ошибками (код {exit_code})",
                text_color=("#c62828", "#ef5350"),
            )
            self.log(f"[ТЕСТЫ] Завершены с кодом {exit_code}.")

    def stop_tests_run(self):
        proc = self._test_process
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
            self._append_test_line("\n[ОСТАНОВЛЕНО ПОЛЬЗОВАТЕЛЕМ]\n")

    def copy_test_results(self, as_file: bool = False):
        raw_output = self.test_output_box.get("1.0", "end-1c").strip()
        if not raw_output:
            self.test_status_label.configure(
                text="⚠ Вывод тестов пуст — нечего копировать",
                text_color=("#c62828", "#ef5350"),
            )
            return

        tokens, _, _ = estimate_tokens_smart(raw_output)
        lines_cnt = raw_output.count("\n") + 1

        if as_file:
            ok_file, info_or_err = copy_text_as_file_to_clipboard(
                self.app_dir, "pytest_output", raw_output + "\n"
            )
            if not ok_file:
                self.test_status_label.configure(
                    text=f"✖ {info_or_err}", text_color=("#c62828", "#ef5350")
                )
                return
            self.test_status_label.configure(
                text=f"✔ Лог тестов в буфере как файл: {info_or_err} (~{format_number_spaced(tokens)} ток.)",
                text_color=("#2e7d32", "#81c784"),
            )
            self.log(f"[ТЕСТЫ -> ФАЙЛ] {info_or_err} ({lines_cnt} строк)")
            return

        self.clipboard_clear()
        self.clipboard_append(raw_output)
        self.update()
        self.test_status_label.configure(
            text=f"✔ Лог тестов скопирован (~{format_number_spaced(tokens)} ток.)",
            text_color=("#2e7d32", "#81c784"),
        )
        self.log(f"[ТЕСТЫ -> ТЕКСТ] Скопировано {lines_cnt} строк (~{tokens} токенов).")
