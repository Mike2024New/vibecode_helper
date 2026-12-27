import customtkinter as ctk


class SkippedCorruptFilesDialog(ctk.CTkToplevel):
    """Модальное окно со списком файлов, пропущенных из-за разрыва разметки чата."""

    def __init__(self, parent, skipped_paths: list[str], saved_count: int):
        super().__init__(parent)
        self.parent_app = parent

        self.title("Обнаружен разрыв разметки чата")
        self.geometry("480x320")
        self.resizable(False, False)

        if getattr(parent, "is_pinned", False):
            self.attributes("-topmost", True)

        self.transient(parent)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        if saved_count > 0:
            header_text = "Удалось скопировать всё кроме файлов:"
            sub_text = f"Успешно записано файлов: {saved_count}. Пропущены из-за обрыва блока:"
        else:
            header_text = "Не удалось скопировать файлы (обнаружен обрыв разметки):"
            sub_text = "Попросите ИИ переслать заново следующие файлы:"

        ctk.CTkLabel(
            self,
            text=header_text,
            font=("Arial", 14, "bold"),
            text_color=("#d84315", "#ffb74d"),
            anchor="w",
        ).grid(row=0, column=0, padx=18, pady=(14, 2), sticky="ew")

        ctk.CTkLabel(
            self,
            text=sub_text,
            font=("Arial", 11),
            text_color=("gray35", "gray70"),
            anchor="w",
        ).grid(row=1, column=0, padx=18, pady=(0, 8), sticky="ew")

        files_lines = "\n".join(f"- {p}" for p in skipped_paths)
        self.share_text = f"Удалось скопировать всё кроме файлов:\n{files_lines}"

        self.list_box = ctk.CTkTextbox(self, font=("Consolas", 13), wrap="none")
        self.list_box.grid(row=2, column=0, padx=18, pady=(0, 12), sticky="nsew")
        self.list_box.insert("1.0", self.share_text)
        self.list_box.configure(state="disabled")

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=3, column=0, padx=18, pady=(0, 14), sticky="ew")

        self.copy_btn = ctk.CTkButton(
            btn_row,
            text="📋 Скопировать для ИИ",
            width=185,
            height=34,
            font=("Arial", 12, "bold"),
            fg_color="#1565C0",
            hover_color="#0D47A1",
            command=self.copy_report_to_clipboard,
        )
        self.copy_btn.pack(side="left")

        ctk.CTkButton(
            btn_row,
            text="Закрыть",
            width=100,
            height=34,
            font=("Arial", 12, "bold"),
            fg_color=("gray75", "#3a3a3a"),
            hover_color=("gray65", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.destroy,
        ).pack(side="right")

    def copy_report_to_clipboard(self):
        self.parent_app.clipboard_clear()
        self.parent_app.clipboard_append(self.share_text)
        self.parent_app.update()
        self.copy_btn.configure(text="✔ Скопировано в буфер", fg_color="#2e7d32")
