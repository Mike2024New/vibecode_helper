import threading
import customtkinter as ctk

from ..stt_downloader import (
    BUILTIN_STT_MODELS,
    ModelInstallState,
    download_stt_model,
    get_model_install_state,
)
from .stt_dialog_widgets import build_stt_model_dialog_ui
from .stt_model_card import create_builtin_stt_card


class STTModelDialog(ctk.CTkToplevel):
    """Модальное окно выбора, скачивания и докачки локальных моделей GigaAM (ONNX)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent_app = parent
        self.models = []
        self._cancel_event: threading.Event | None = None
        self._is_downloading = False

        self.title("🎙 Модели STT (GigaAM ONNX)")
        self.geometry("620x475")
        self.minsize(560, 420)

        if getattr(parent, "is_pinned", False):
            self.attributes("-topmost", True)

        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._on_dialog_close)

        self.selected_model_var = ctk.StringVar(
            value=getattr(parent, "stt_model", "gigaam-v3-e2e-ctc")
        )

        build_stt_model_dialog_ui(self)
        self.refresh_models_list()

    def refresh_models_list(self):
        for widget in self.models_scroll.winfo_children():
            widget.destroy()

        models_root = self.parent_app.stt_engine.models_root
        self.models = self.parent_app.stt_engine.list_models()

        builtin_states: list[ModelInstallState] = [
            get_model_install_state(models_root, spec) for spec in BUILTIN_STT_MODELS
        ]

        installed_names = [m.folder_name for m in self.models]
        if installed_names and self.selected_model_var.get() not in installed_names:
            self.selected_model_var.set(installed_names[0])

        row_idx = 0
        for state in builtin_states:
            create_builtin_stt_card(
                parent=self.models_scroll,
                row_idx=row_idx,
                state=state,
                selected_var=self.selected_model_var,
                is_downloading=self._is_downloading,
                on_start_download=self.start_model_download,
            )
            row_idx += 1

        builtin_folders = {s.folder_name for s in BUILTIN_STT_MODELS}
        for custom in self.models:
            if custom.folder_name in builtin_folders:
                continue
            card = ctk.CTkFrame(
                self.models_scroll,
                fg_color=("gray95", "#2b2b2b"),
                corner_radius=8,
                border_width=1,
                border_color=("gray75", "#3d3d3d"),
            )
            card.grid(row=row_idx, column=0, padx=4, pady=4, sticky="ew")
            card.grid_columnconfigure(1, weight=1)

            ctk.CTkRadioButton(
                card,
                text="",
                width=24,
                variable=self.selected_model_var,
                value=custom.folder_name,
            ).grid(row=0, column=0, padx=(10, 4), pady=10)

            ctk.CTkLabel(
                card,
                text=f"{custom.folder_name} (пользовательская)",
                font=("Consolas", 12, "bold"),
                anchor="w",
            ).grid(row=0, column=1, padx=6, pady=10, sticky="ew")
            row_idx += 1

    def start_model_download(self, state: ModelInstallState, include_fp32: bool):
        if self._is_downloading:
            return

        self._is_downloading = True
        self._cancel_event = threading.Event()
        self.pause_btn.grid()
        self.refresh_btn.configure(state="disabled")
        self.dl_progress_bar.set(0)
        self.dl_status_label.configure(
            text=f"⏳ Подключение к Hugging Face ({state.spec.folder_name})...",
            text_color=("#1565C0", "#64b5f6"),
        )
        self.refresh_models_list()

        models_root = self.parent_app.stt_engine.models_root
        cancel_ev = self._cancel_event

        def on_progress(done_bytes: int, total_bytes: int, speed_mb_s: float, filename: str):
            ratio = min(1.0, done_bytes / total_bytes) if total_bytes > 0 else 0.0
            done_mb = done_bytes / (1024 * 1024)
            total_mb = total_bytes / (1024 * 1024)
            spd_str = f" | {speed_mb_s:.1f} МБ/с" if speed_mb_s > 0.05 else ""
            msg = f"⬇ {filename}: {done_mb:.1f} / {total_mb:.1f} МБ ({ratio * 100:.0f}%){spd_str}"

            def update_ui():
                if not self.winfo_exists():
                    return
                self.dl_progress_bar.set(ratio)
                self.dl_status_label.configure(text=msg, text_color=("#1565C0", "#64b5f6"))

            try:
                self.after(0, update_ui)
            except RuntimeError:
                pass

        def worker():
            ok, final_msg = download_stt_model(
                models_root=models_root,
                spec=state.spec,
                include_fp32=include_fp32,
                cancel_event=cancel_ev,
                progress_callback=on_progress,
            )

            def finish_ui():
                self._is_downloading = False
                self._cancel_event = None
                if not self.winfo_exists():
                    return

                self.pause_btn.grid_remove()
                self.refresh_btn.configure(state="normal")
                self.parent_app.stt_engine.reset_cached_model()

                if ok:
                    self.dl_progress_bar.set(1.0)
                    self.dl_status_label.configure(
                        text=f"✔ {final_msg}", text_color=("#2e7d32", "#81c784")
                    )
                    self.selected_model_var.set(state.spec.folder_name)
                    self.parent_app.log(f"[STT] {final_msg}")
                else:
                    self.dl_status_label.configure(
                        text=f"⚠ {final_msg}", text_color=("#e65100", "#ffb74d")
                    )
                    self.parent_app.log(f"[STT] {final_msg}")

                self.refresh_models_list()

            try:
                self.after(0, finish_ui)
            except RuntimeError:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def pause_download(self):
        if self._cancel_event is not None:
            self._cancel_event.set()
        self.dl_status_label.configure(
            text="⏳ Остановка загрузки (сохранение прогресса для докачки)...",
            text_color=("#e65100", "#ffb74d"),
        )

    def _on_dialog_close(self):
        if self._cancel_event is not None:
            self._cancel_event.set()
        self.destroy()

    def on_apply(self):
        chosen_model = self.selected_model_var.get().strip()
        prefer_int8 = "INT8" in self.quant_switch.get()

        installed_names = {m.folder_name for m in self.models}
        if chosen_model and chosen_model in installed_names:
            self.parent_app.stt_model = chosen_model
            self.parent_app.stt_prefer_int8 = prefer_int8
            self.parent_app.save_presets_config()
            self.parent_app.stt_engine.reset_cached_model()

            quant_lbl = "INT8" if prefer_int8 else "FP32"
            self.parent_app.log(f"[STT] Выбрана модель: {self.parent_app.stt_model} ({quant_lbl})")
        self._on_dialog_close()
