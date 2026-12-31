import subprocess
import threading

from ..clipboard_files import copy_text_as_file_to_clipboard
from ..test_runner import detect_project_test_command, spawn_test_process
from ..token_estimator import estimate_tokens_smart, format_number_spaced

class TestsExecutorMixin:
    """Последовательное выполнение очереди профилей тестов и стриминг вывода в реальном времени."""

    def _append_test_line(self, line: str, force_tag: str | None = None):
        if getattr(self, "_is_closing", False) or not self.test_output_box.winfo_exists():
            return

        tag = force_tag
        if tag is None:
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

    def start_single_test_profile(self, profile: dict):
        self._execute_test_profiles_queue([dict(profile)])

    def start_selected_tests_group(self):
        selected = [dict(p) for p in getattr(self, "test_profiles", []) if p.get("selected", False)]
        if not selected:
            return
        self._execute_test_profiles_queue(selected)

    def _execute_test_profiles_queue(self, queue: list[dict]):
        if self._test_running or not queue:
            return

        self._test_running = True
        self._test_cancel_requested = False
        self.stop_tests_btn.configure(state="normal")
        self.render_test_profile_cards()

        self.test_output_box.configure(state="normal")
        self.test_output_box.delete("1.0", "end")
        self.test_output_box.configure(state="disabled")

        total = len(queue)
        self.test_status_label.configure(
            text=f"⏳ Запуск тестов ({total} набор.)...",
            text_color=("#1565C0", "#64b5f6"),
        )
        self.log(f"[ТЕСТЫ] Запуск очереди из {total} профил(я/ей).")

        def _queue_worker():
            all_ok = True
            failed_name = ""
            final_code = 0

            for idx, prof in enumerate(queue, start=1):
                if self._test_cancel_requested or getattr(self, "_is_closing", False):
                    all_ok = False
                    break

                prof_name = prof.get("name", f"Набор {idx}")
                work_dir = prof.get("work_dir", ".")
                venv_path = prof.get("venv_path", "")
                pytest_args = prof.get("pytest_args", "-v")

                cmd_str, env_hint = detect_project_test_command(
                    self.project_root,
                    work_dir=work_dir,
                    venv_path=venv_path,
                    pytest_args=pytest_args,
                )
                header = (
                    f"=== [{idx}/{total}] {prof_name} (папка: {work_dir} | среда: {env_hint}) ===\n"
                    f"$ {cmd_str}\n\n"
                )
                self.after(0, lambda h=header: self._append_test_line(h, "header_line"))
                self.after(
                    0,
                    lambda n=prof_name, i=idx: self.test_status_label.configure(
                        text=f"⏳ [{i}/{total}] Выполняется: {n}...",
                        text_color=("#1565C0", "#64b5f6"),
                    )
                    if self.test_status_label.winfo_exists()
                    else None,
                )

                try:
                    proc = spawn_test_process(cmd_str, self.project_root, work_dir=work_dir)
                    self._test_process = proc
                    assert proc.stdout is not None
                    for raw_line in proc.stdout:
                        if getattr(self, "_is_closing", False):
                            break
                        self.after(0, lambda ln=raw_line: self._append_test_line(ln))
                    code = proc.wait()
                    self._test_process = None
                except Exception as exc:
                    self._test_process = None
                    self.after(
                        0,
                        lambda m=f"\n[ОШИБКА ЗАПУСКА] {exc}\n": self._append_test_line(m, "fail_line"),
                    )
                    all_ok = False
                    failed_name = prof_name
                    final_code = -1
                    break

                if code != 0:
                    all_ok = False
                    failed_name = prof_name
                    final_code = code
                    self.after(
                        0,
                        lambda c=code, n=prof_name: self._append_test_line(
                            f"\n✖ Профиль «{n}» завершился с кодом {c}\n\n", "fail_line"
                        ),
                    )
                    break

                self.after(
                    0,
                    lambda n=prof_name: self._append_test_line(
                        f"\n✔ Профиль «{n}» пройден успешно (код 0)\n\n", "pass_line"
                    ),
                )

            self.after(
                0,
                lambda ok=all_ok, fn=failed_name, c=final_code: self._on_tests_queue_finished(
                    ok, fn, c
                ),
            )

        threading.Thread(target=_queue_worker, daemon=True).start()

    def _on_tests_queue_finished(self, all_ok: bool, failed_name: str, exit_code: int):
        self._test_running = False
        self._test_process = None
        if getattr(self, "_is_closing", False):
            return

        if self.stop_tests_btn.winfo_exists():
            self.stop_tests_btn.configure(state="disabled")
        self.render_test_profile_cards()

        if self._test_cancel_requested:
            self.test_status_label.configure(
                text="⏹ Прогон тестов остановлен пользователем",
                text_color=("#e65100", "#ffb74d"),
            )
            self.log("[ТЕСТЫ] Остановлено пользователем.")
        elif all_ok:
            self.test_status_label.configure(
                text="✔ Все выбранные тесты пройдены (код 0)",
                text_color=("#2e7d32", "#81c784"),
            )
            self.log("[ТЕСТЫ] Успешно завершены (код 0).")
        else:
            self.test_status_label.configure(
                text=f"✖ Ошибка в профиле «{failed_name}» (код {exit_code})",
                text_color=("#c62828", "#ef5350"),
            )
            self.log(f"[ТЕСТЫ] Ошибка в «{failed_name}» (код {exit_code}).")

    def stop_tests_run(self):
        self._test_cancel_requested = True
        proc = self._test_process
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
            self._append_test_line("\n[ОСТАНОВЛЕНО ПОЛЬЗОВАТЕЛЕМ]\n", "fail_line")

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
