from tkinter import messagebox
import customtkinter as ctk


class PromptEditorDialog(ctk.CTkToplevel):
    """Модальное окно создания, редактирования или просмотра мини-промпта."""

    def __init__(self, parent, prompt_item: dict | None = None):
        super().__init__(parent)
        self.result: dict | None = None

        is_edit = prompt_item is not None
        is_readonly = bool(prompt_item.get("is_system")) if prompt_item else False

        if is_readonly:
            title = "Просмотр системного промпта (только чтение)"
        elif is_edit:
            title = "Редактировать мини-промпт"
        else:
            title = "Новый мини-промпт"

        self.title(title)
        self.geometry("500x370")
        self.resizable(False, False)

        if parent.is_pinned:
            self.attributes("-topmost", True)

        self.transient(parent)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(
            self, text="Название промпта:", font=("Arial", 13, "bold")
        ).grid(row=0, column=0, padx=18, pady=(14, 4), sticky="w")

        self.name_entry = ctk.CTkEntry(
            self,
            placeholder_text="Например: Писать полный код без сокращений",
            height=36,
            font=("Consolas", 13),
        )
        self.name_entry.grid(row=1, column=0, padx=18, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(
            self,
            text="Текст инструкции для ИИ:",
            font=("Arial", 13, "bold"),
        ).grid(row=2, column=0, padx=18, pady=(4, 4), sticky="w")

        self.text_box = ctk.CTkTextbox(self, font=("Consolas", 13), wrap="word")
        self.text_box.grid(row=3, column=0, padx=18, pady=(0, 12), sticky="nsew")

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=4, column=0, padx=18, pady=(0, 16), sticky="e")

        if prompt_item:
            self.name_entry.insert(0, prompt_item.get("name", ""))
            self.text_box.insert("1.0", prompt_item.get("text", ""))

        if is_readonly:
            self.name_entry.configure(state="disabled")
            self.text_box.configure(state="disabled")
            ctk.CTkButton(
                btn_row,
                text="Закрыть",
                width=110,
                height=36,
                font=("Arial", 13, "bold"),
                command=self.destroy,
            ).pack(side="left")
        else:
            ctk.CTkButton(
                btn_row,
                text="Отмена",
                width=100,
                height=36,
                fg_color=("gray75", "#3a3a3a"),
                hover_color=("gray65", "#4a4a4a"),
                text_color=("gray10", "white"),
                command=self.destroy,
            ).pack(side="left", padx=(0, 10))

            ctk.CTkButton(
                btn_row,
                text="Сохранить",
                width=120,
                height=36,
                font=("Arial", 13, "bold"),
                command=self.on_save,
            ).pack(side="left")

    def on_save(self):
        name = self.name_entry.get().strip()
        text = self.text_box.get("1.0", "end").strip()

        if not name:
            messagebox.showwarning("Ошибка", "Укажите название промпта!", parent=self)
            return
        if not text:
            messagebox.showwarning("Ошибка", "Введите текст инструкции!", parent=self)
            return

        self.result = {
            "name": name,
            "text": text,
            "enabled": True,
            "is_system": False,
        }
        self.destroy()
