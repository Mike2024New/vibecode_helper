import threading
from .stt_model_dialog import STTModelDialog


class NotepadSTTMixin:
    """Логика голосового ввода (STT: toggle и Push-to-Talk) и выбора моделей GigaAM."""

    def open_stt_model_dialog(self):
        """Открывает модальное окно выбора локальной модели GigaAM."""
        if self.stt_engine.is_recording:
            self._set_notepad_status("⚠ Сначала остановите текущую запись", is_error=True)
            return
        dlg = STTModelDialog(self)
        self.wait_window(dlg)

    def _set_mic_button_recording_style(self, is_recording: bool):
        """Делает кнопку микрофона ярко-красной во время записи и возвращает обратно после."""
        if not hasattr(self, "stt_record_btn") or not self.stt_record_btn.winfo_exists():
            return
        if is_recording:
            self.stt_record_btn.configure(
                text="🔴 ⏹",
                width=54,
                fg_color="#d32f2f",
                hover_color="#b71c1c",
                border_width=2,
                border_color="#ff8a80",
                text_color="white",
            )
        else:
            self.stt_record_btn.configure(
                text="🎙",
                width=36,
                fg_color="#37474F",
                hover_color="#263238",
                border_width=0,
                text_color="white",
            )

    def start_stt_recording(self, is_ptt: bool = False) -> bool:
        """Запускает запись с микрофона (для toggle-кнопки или Push-to-Talk)."""
        if getattr(self, "_stt_busy", False) or self.stt_engine.is_recording:
            return False

        models = self.stt_engine.list_models()
        if not models:
            self._set_notepad_status(
                "⚠ Папка models/ пуста — выберите или добавьте модели", is_error=True
            )
            if not is_ptt:
                self.open_stt_model_dialog()
            return False

        ok, msg = self.stt_engine.start_recording()
        if not ok:
            self._set_notepad_status(f"✖ {msg}", is_error=True)
            return False

        self._stt_ptt_active = is_ptt
        self._set_mic_button_recording_style(True)
        self.update_idletasks()

        if is_ptt:
            hk_name = getattr(self, "hotkeys", {}).get("stt_ptt", "Ctrl+Space")
            self._set_notepad_status(
                f"🔴 Запись... Отпустите [{hk_name}] для вставки", persistent=True
            )
        else:
            self._set_notepad_status(f"🔴 {msg}", persistent=True)
        return True

    def stop_stt_recording_and_transcribe(self):
        """Останавливает запись и запускает фоновое распознавание речи."""
        if getattr(self, "_stt_busy", False) or not self.stt_engine.is_recording:
            return

        self._stt_ptt_active = False
        self._stt_busy = True
        self.stt_record_btn.configure(
            text="⏳",
            width=36,
            fg_color="#e65100",
            hover_color="#bf360c",
            border_width=0,
            state="disabled",
        )
        self._set_notepad_status("⏳ Распознавание речи...", persistent=True)

        audio = self.stt_engine.stop_recording_and_get_audio()
        model_folder = getattr(self, "stt_model", "gigaam-v3-e2e-ctc")
        prefer_int8 = bool(getattr(self, "stt_prefer_int8", True))

        def recognize_worker():
            ok, text_or_err = self.stt_engine.transcribe_audio(
                audio=audio,
                folder_name=model_folder,
                prefer_int8=prefer_int8,
            )

            def apply_result():
                self._stt_busy = False
                if getattr(self, "_is_closing", False):
                    return
                if self.stt_record_btn.winfo_exists():
                    self.stt_record_btn.configure(state="normal")
                    self._set_mic_button_recording_style(False)

                if not ok:
                    self._set_notepad_status(f"⚠ {text_or_err}", is_error=True)
                    return

                self._insert_recognized_text_at_cursor(text_or_err)
                self._set_notepad_status(
                    f"✔ Распознано ({model_folder}): +{len(text_or_err)} симв."
                )

            try:
                self.after(0, apply_result)
            except RuntimeError:
                pass

        threading.Thread(target=recognize_worker, daemon=True).start()

    def toggle_stt_recording(self):
        """Переключатель записи голоса по клику мышью."""
        if getattr(self, "_stt_busy", False):
            return

        if not self.stt_engine.is_recording:
            self.start_stt_recording(is_ptt=False)
        else:
            self.stop_stt_recording_and_transcribe()

    def _insert_recognized_text_at_cursor(self, recognized_text: str):
        """Вставляет распознанную фразу в текущую позицию курсора блокнота."""
        cleaned = recognized_text.strip()
        if not cleaned:
            return

        before_cursor = self.notepad_textbox.get("1.0", "insert")
        prefix = ""
        if before_cursor and not before_cursor[-1].isspace():
            prefix = " "

        self.notepad_textbox.insert("insert", f"{prefix}{cleaned}")
        self.notepad_textbox.see("insert")
        self.recalculate_notepad_stats()
