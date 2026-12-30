import subprocess
import threading

from ..clipboard_files import copy_text_as_file_to_clipboard
from ..test_runner import detect_project_test_command, spawn_test_process
from ..token_estimator import estimate_tokens_smart, format_number_spaced
from .tests_widgets import build_tests_tab_layout


class TestsTabMixin:
    """Логика и обработчики вкладки «⁶ 🧪 Тесты» (живой стриминг pytest / .venv / uv)."""

    def build_tests_tab(self):
        self._test_process: subprocess.Popen | None = None
        self._test_running = False
        build_tests_tab_layout(self)
        self.refresh_detected_test_command()

    def refresh_detected_test_command(self):
        cmd_str, source_hint = detect_project_test_command(self.project_root)
        if hasattr(self, "test_cmd_entry") and self.test_cmd_entry.winfo_exists():
            self.test_cmd_entry.delete(0, "end")
            self.test_cmd_entry.insert(0, cmd_str)
        if hasattr(self, "test_env_badge") and self.test_env_badge.winfo_exists():
            self.test_env_badge.configure(text=f"Среда: {source_hint}")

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

        try:
            proc = spawn_test_process(cmd_str, self.project_root)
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
