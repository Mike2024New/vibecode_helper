import customtkinter as ctk
from ..stt_engine import LocalSTTModelInfo

class STTModelDialog(ctk.CTkToplevel):
    """Модальное окно выбора локальной модели GigaAM (ONNX) и точности распознавания."""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent_app = parent
        self.models: list[LocalSTTModelInfo] = []

        self.title("🎙 Выбор локальной модели STT (GigaAM)")
        self.geometry("540x410")
        self.minsize(480, 350)

        if getattr(parent, "is_pinned", False):
            self.attributes("-topmost", True)

        self.transient(parent)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Верхняя строка: путь к папке models и кнопка обновления
        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.grid(row=0, column=0, padx=16, pady=(12, 4), sticky="ew")

        ctk.CTkLabel(
            top_row,
            text="Доступные модели в папке models/:",
            font=("Arial", 13, "bold"),
        ).pack(side="left")

        ctk.CTkButton(
            top_row,
            text="🔄 Обновить",
            width=100,
            height=28,
            font=("Arial", 11, "bold"),
            fg_color="#37474F",
            hover_color="#263238",
            command=self.refresh_models_list,
        ).pack(side="right")

        models_path_str = str(parent.stt_engine.models_root)
        ctk.CTkLabel(
            self,
            text=f"Путь: {models_path_str}",
            font=("Consolas", 11),
            text_color=("gray35", "gray70"),
            anchor="w",
        ).grid(row=1, column=0, padx=16, pady=(0, 6), sticky="ew")

        # Список найденных моделей
        self.models_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=("gray88", "#1e1e1e"),
            corner_radius=8,
        )
        self.models_scroll.grid(row=2, column=0, padx=16, pady=(0, 8), sticky="nsew")
        self.models_scroll.grid_columnconfigure(0, weight=1)

        self.selected_model_var = ctk.StringVar(
            value=getattr(parent, "stt_model", "gigaam-v3-e2e-ctc")
        )

        # Настройка квантования (INT8 / FP32)
        quant_card = ctk.CTkFrame(
            self,
            fg_color=("gray86", "#242424"),
            corner_radius=8,
        )
        quant_card.grid(row=3, column=0, padx=16, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(
            quant_card,
            text="Точность весов:",
            font=("Arial", 12, "bold"),
        ).pack(side="left", padx=(12, 10), pady=8)

        self.quant_switch = ctk.CTkSegmentedButton(
            quant_card,
            values=["⚡ INT8 (быстрее)", "🎯 FP32 (точнее)"],
            width=260,
            height=28,
            font=("Arial", 12),
        )
        is_int8 = bool(getattr(parent, "stt_prefer_int8", True))
        self.quant_switch.set("⚡ INT8 (быстрее)" if is_int8 else "🎯 FP32 (точнее)")
        self.quant_switch.pack(side="left", pady=8)

        # Нижние кнопки
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=4, column=0, padx=16, pady=(0, 14), sticky="ew")

        ctk.CTkButton(
            btn_row,
            text="Отмена",
            width=95,
            height=34,
            font=("Arial", 12),
            fg_color=("gray75", "#3a3a3a"),
            hover_color=("gray65", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_row,
            text="✔ Применить",
            width=125,
            height=34,
            font=("Arial", 12, "bold"),
            fg_color="#2e7d32",
            hover_color="#1b5e20",
            command=self.on_apply,
        ).pack(side="right")

        self.refresh_models_list()

    def refresh_models_list(self):
        for widget in self.models_scroll.winfo_children():
            widget.destroy()

        self.models = self.parent_app.stt_engine.list_models()
        if not self.models:
            ctk.CTkLabel(
                self.models_scroll,
                text=(
                    "В папке models/ не найдено ни одной ONNX-модели.\n"
                    "Поместите туда папки с файлами .onnx (например,\n"
                    "gigaam-multilingual-ctc-onnx и gigaam-v3-e2e-ctc)."
                ),
                font=("Arial", 12),
                text_color=("#c62828", "#ef5350"),
                justify="center",
            ).grid(row=0, column=0, pady=28, padx=12)
            return

        available_names = [m.folder_name for m in self.models]
        if self.selected_model_var.get() not in available_names:
            self.selected_model_var.set(available_names[0])

        for idx, info in enumerate(self.models):
            card = ctk.CTkFrame(
                self.models_scroll,
                fg_color=("gray95", "#2b2b2b"),
                corner_radius=8,
                border_width=1,
                border_color=("gray75", "#3d3d3d"),
            )
            card.grid(row=idx, column=0, padx=4, pady=4, sticky="ew")
            card.grid_columnconfigure(1, weight=1)

            ctk.CTkRadioButton(
                card,
                text="",
                width=24,
                variable=self.selected_model_var,
                value=info.folder_name,
            ).grid(row=0, column=0, padx=(10, 4), pady=10)

            info_box = ctk.CTkFrame(card, fg_color="transparent")
            info_box.grid(row=0, column=1, padx=(2, 8), pady=6, sticky="ew")

            weights_tags = []
            if info.has_int8:
                weights_tags.append("INT8")
            if info.has_fp32:
                weights_tags.append("FP32")
            tags_str = f"[{' / '.join(weights_tags)}]" if weights_tags else ""

            ctk.CTkLabel(
                info_box,
                text=f"{info.folder_name}  {tags_str}",
                font=("Consolas", 13, "bold"),
                anchor="w",
            ).pack(anchor="w")

            ctk.CTkLabel(
                info_box,
                text=info.description,
                font=("Arial", 11),
                text_color=("gray35", "gray70"),
                anchor="w",
            ).pack(anchor="w")

    def on_apply(self):
        chosen_model = self.selected_model_var.get().strip()
        prefer_int8 = "INT8" in self.quant_switch.get()

        if chosen_model:
            self.parent_app.stt_model = chosen_model
        self.parent_app.stt_prefer_int8 = prefer_int8
        self.parent_app.save_presets_config()

        if hasattr(self.parent_app, "_update_stt_model_badge"):
            self.parent_app._update_stt_model_badge()

        quant_lbl = "INT8" if prefer_int8 else "FP32"
        self.parent_app.log(f"[STT] Выбрана модель: {self.parent_app.stt_model} ({quant_lbl})")
        self.destroy()
