import threading
from .stt_model_dialog import STTModelDialog


class NotepadSTTMixin:
    """Логика голосового ввода (STT) и выбора локальных моделей GigaAM для блокнота."""

    def open_stt_model_dialog(self):
        """Открывает модальное окно выбора локальной модели GigaAM."""
        if self.stt_engine.is_recording:
            self._set_notepad_status("⚠ Сначала остановите текущую запись", is_error=True)
            return
        dlg = STTModelDialog(self)
        self.wait_window(dlg)

    def toggle_stt_recording(self):
        """Переключатель записи голоса: 1-й клик — старт записи, 2-й клик — распознавание и вставка."""
        if getattr(self, "_stt_busy", False):
            return

        if not self.stt_engine.is_recording:
            models = self.stt_engine.list_models()
            if not models:
                self._set_notepad_status(
                    "⚠ Папка models/ пуста — выберите или добавьте модели", is_error=True
                )
                self.open_stt_model_dialog()
                return

            ok, msg = self.stt_engine.start_recording()
            if not ok:
                self._set_notepad_status(f"✖ {msg}", is_error=True)
                return

            self.stt_record_btn.configure(
                text="⏹",
                fg_color="#c62828",
                hover_color="#8e0000",
            )
            self._set_notepad_status(msg, persistent=True)
            return

        # Останавливаем запись и запускаем распознавание в фоновом потоке
        self._stt_busy = True
        self.stt_record_btn.configure(
            text="⏳",
            fg_color="#e65100",
            hover_color="#bf360c",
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
                    self.stt_record_btn.configure(
                        text="🎙",
                        fg_color="#37474F",
                        hover_color="#263238",
                        state="normal",
                    )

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
