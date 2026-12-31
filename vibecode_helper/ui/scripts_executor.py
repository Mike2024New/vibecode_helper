import subprocess
import threading

from ..clipboard_files import copy_text_as_file_to_clipboard
from ..script_runner import build_script_display_command, spawn_script_process
from ..token_estimator import estimate_tokens_smart, format_number_spaced


def _decode_console_line(raw_line: bytes | str) -> str:
    if isinstance(raw_line, str):
        return raw_line
    for enc in ("utf-8", "cp866", "cp1251"):
        try:
            return raw_line.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw_line.decode("utf-8", errors="replace")


class ScriptsExecutorMixin:
    """Последовательное выполнение очереди скриптов, живой стриминг терминала и копирование лога."""

    def _append_script_output(self, text_chunk: str, tag: str | None = None):
        if getattr(self, "_is_closing", False) or not self.scripts_output_box.winfo_exists():
            return

        if tag is None:
            low = text_chunk.lower()
            if " passed" in low or text_chunk.lstrip().startswith("✔"):
                tag = "ok_line"
            elif (
                " failed" in low
                or " error" in low
                or "traceback" in low
                or "[ошибка" in low
                or text_chunk.lstrip().startswith("✖")
            ):
                tag = "err_line"
            elif " passed" in low or "success" in low or "готово" in low or "успешно" in low:
                tag = "ok_line"
            elif text_chunk.startswith("=") or text_chunk.startswith("_"):
                tag = "cmd_line"

        self.scripts_output_box.configure(state="normal")
        if tag:
            self.scripts_output_box.insert("end", text_chunk, tag)
        else:
            self.scripts_output_box.insert("end", text_chunk)
        self.scripts_output_box.see("end")
        self.scripts_output_box.configure(state="disabled")

    def clear_scripts_output(self):
        if self._script_running:
            return
        self.scripts_output_box.configure(state="normal")
        self.scripts_output_box.delete("1.0", "end")
        self.scripts_output_box.configure(state="disabled")
        self.scripts_status_label.configure(
            text="Терминал очищен", text_color=("gray35", "gray70")
        )

    def start_single_script(self, script_item: dict):
        self._execute_scripts_queue([dict(script_item)])

    def start_selected_scripts_group(self):
        selected = [dict(s) for s in getattr(self, "scripts", []) if s.get("selected", False)]
        if not selected:
            return
        self._execute_scripts_queue(selected)

    def _execute_scripts_queue(self, queue: list[dict]):
        if self._script_running or not queue:
            return

        self._script_running = True
        self._script_cancel_requested = False
        self.stop_script_btn.configure(state="normal")
        self.render_script_cards()

        self.scripts_output_box.configure(state="normal")
        self.scripts_output_box.delete("1.0", "end")
        self.scripts_output_box.configure(state="disabled")

        total = len(queue)
        self.scripts_status_label.configure(
            text=f"⏳ Выполнение ({total} шаг.)...",
            text_color=("#1565C0", "#64b5f6"),
        )
        self.log(f"[СКРИПТЫ] Запуск очереди из {total} команд(ы).")

        def _queue_worker():
            final_ok = True
            failed_step_name = ""
            final_code = 0

            for idx, item in enumerate(queue, start=1):
                if self._script_cancel_requested or getattr(self, "_is_closing", False):
                    final_ok = False
                    break

                step_name = item.get("name", f"Шаг {idx}")
                cwd_disp = item.get("work_dir", ".")
                cmd_disp = build_script_display_command(item)
                header = f"=== [{idx}/{total}] {step_name} (папка: {cwd_disp}) ===\n$ {cmd_disp}\n\n"
                self.after(0, lambda h=header: self._append_script_output(h, "cmd_line"))
                self.after(
                    0,
                    lambda n=step_name, i=idx: self.scripts_status_label.configure(
                        text=f"⏳ [{i}/{total}] Выполняется: {n}...",
                        text_color=("#1565C0", "#64b5f6"),
                    )
                    if self.scripts_status_label.winfo_exists()
                    else None,
                )

                try:
                    proc = spawn_script_process(item, self.project_root)
                    self._script_process = proc
                    assert proc.stdout is not None
                    for raw_line in iter(proc.stdout.readline, b""):
                        if getattr(self, "_is_closing", False):
                            break
                        decoded_line = _decode_console_line(raw_line)
                        self.after(0, lambda ln=decoded_line: self._append_script_output(ln))
                    code = proc.wait()
                    self._script_process = None
                except Exception as exc:
                    self._script_process = None
                    self.after(
                        0,
                        lambda m=f"\n[ОШИБКА ЗАПУСКА] {exc}\n": self._append_script_output(m, "err_line"),
                    )
                    final_ok = False
                    failed_step_name = step_name
                    final_code = -1
                    break

                if code != 0:
                    final_ok = False
                    failed_step_name = step_name
                    final_code = code
                    self.after(
                        0,
                        lambda c=code, n=step_name: self._append_script_output(
                            f"\n✖ Шаг «{n}» завершился с кодом {c}\n\n", "err_line"
                        ),
                    )
                    break

                self.after(
                    0,
                    lambda n=step_name: self._append_script_output(
                        f"\n✔ Шаг «{n}» завершён успешно (код 0)\n\n", "ok_line"
                    ),
                )

            self.after(
                0,
                lambda ok=final_ok, f_name=failed_step_name, c=final_code: self._on_scripts_queue_finished(
                    ok, f_name, c
                ),
            )

        threading.Thread(target=_queue_worker, daemon=True).start()

    def _on_scripts_queue_finished(self, all_ok: bool, failed_name: str, exit_code: int):
        self._script_running = False
        self._script_process = None
        if getattr(self, "_is_closing", False):
            return

        if self.stop_script_btn.winfo_exists():
            self.stop_script_btn.configure(state="disabled")
        self.render_script_cards()

        if self._script_cancel_requested:
            self.scripts_status_label.configure(
                text="⏹ Выполнение остановлено пользователем",
                text_color=("#e65100", "#ffb74d"),
            )
            self.log("[СКРИПТЫ] Выполнение остановлено.")
        elif all_ok:
            self.scripts_status_label.configure(
                text="✔ Все команды успешно выполнены (код 0)",
                text_color=("#2e7d32", "#81c784"),
            )
            self.log("[СКРИПТЫ] Все команды успешно завершены.")
        else:
            self.scripts_status_label.configure(
                text=f"✖ Сбой на шаге «{failed_name}» (код {exit_code})",
                text_color=("#c62828", "#ef5350"),
            )
            self.log(f"[СКРИПТЫ] Ошибка на «{failed_name}» (код {exit_code}).")

    def stop_script_execution(self):
        self._script_cancel_requested = True
        proc = self._script_process
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
            self._append_script_output("\n[ОСТАНОВЛЕНО ПОЛЬЗОВАТЕЛЕМ]\n", "err_line")

    def copy_scripts_output(self, as_file: bool = False):
        raw_output = self.scripts_output_box.get("1.0", "end-1c").strip()
        if not raw_output:
            self.scripts_status_label.configure(
                text="⚠ Вывод терминала пуст — нечего копировать",
                text_color=("#c62828", "#ef5350"),
            )
            return

        tokens, _, _ = estimate_tokens_smart(raw_output)
        lines_cnt = raw_output.count("\n") + 1

        if as_file:
            ok_file, info_or_err = copy_text_as_file_to_clipboard(
                self.app_dir, "script_output", raw_output + "\n"
            )
            if not ok_file:
                self.scripts_status_label.configure(
                    text=f"✖ {info_or_err}", text_color=("#c62828", "#ef5350")
                )
                return
            self.scripts_status_label.configure(
                text=f"✔ Лог в буфере как файл: {info_or_err} (~{format_number_spaced(tokens)} ток.)",
                text_color=("#2e7d32", "#81c784"),
            )
            self.log(f"[СКРИПТЫ -> ФАЙЛ] {info_or_err} ({lines_cnt} строк)")
            return

        self.clipboard_clear()
        self.clipboard_append(raw_output)
        self.update()
        self.scripts_status_label.configure(
            text=f"✔ Вывод скопирован (~{format_number_spaced(tokens)} ток.)",
            text_color=("#2e7d32", "#81c784"),
        )
        self.log(f"[СКРИПТЫ -> ТЕКСТ] Скопировано {lines_cnt} строк (~{tokens} токенов).")
