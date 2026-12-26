from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk


class PresetEditorDialog(ctk.CTkToplevel):
    """Модальное окно создания / редактирования плашки-шаблона контекста."""

    def __init__(self, parent, preset: dict | None = None):
        super().__init__(parent)
        self.parent_app = parent
        self.result: dict | None = None

        is_edit = preset is not None
        self.title("Редактировать шаблон" if is_edit else "Новый шаблон контекста")
        self.geometry("500x455")
        self.resizable(False, False)

        if parent.is_pinned:
            self.attributes("-topmost", True)

        self.transient(parent)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Название кнопки (плашки):", font=("Arial", 13, "bold")
        ).grid(row=0, column=0, padx=18, pady=(14, 4), sticky="w")

        self.name_entry = ctk.CTkEntry(
            self,
            placeholder_text="Например: backend/ или Документация",
            height=36,
            font=("Consolas", 13),
        )
        self.name_entry.grid(row=1, column=0, padx=18, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(
            self,
            text="Стартовая папка (относительно корня, '.' = весь проект):",
            font=("Arial", 13, "bold"),
        ).grid(row=2, column=0, padx=18, pady=(4, 4), sticky="w")

        path_row = ctk.CTkFrame(self, fg_color="transparent")
        path_row.grid(row=3, column=0, padx=18, pady=(0, 10), sticky="ew")
        path_row.grid_columnconfigure(0, weight=1)

        self.start_entry = ctk.CTkEntry(
            path_row,
            placeholder_text="backend",
            height=36,
            font=("Consolas", 13),
        )
        self.start_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        ctk.CTkButton(
            path_row,
            text="📁 Папка",
            width=90,
            height=36,
            command=self.pick_subfolder,
        ).grid(row=0, column=1)

        ctk.CTkLabel(
            self,
            text="Маски файлов / расширений (через запятую или с новой строки, * поддерживается):",
            font=("Arial", 12, "bold"),
            wraplength=460,
            justify="left",
        ).grid(row=4, column=0, padx=18, pady=(4, 4), sticky="w")

        self.patterns_box = ctk.CTkTextbox(self, height=90, font=("Consolas", 13))
        self.patterns_box.grid(row=5, column=0, padx=18, pady=(0, 10), sticky="ew")

        self.include_only_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self,
            text="Инверсия: брать ТОЛЬКО файлы, подходящие под маски выше\n(если выключено — указанные маски ИСКЛЮЧАЮТСЯ)",
            variable=self.include_only_var,
            font=("Arial", 12),
        ).grid(row=6, column=0, padx=18, pady=(2, 14), sticky="w")

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=7, column=0, padx=18, pady=(4, 16), sticky="e")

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

        if preset:
            self.name_entry.insert(0, preset.get("name", ""))
            self.start_entry.insert(0, preset.get("start_path", "."))
            self.patterns_box.insert("1.0", preset.get("patterns", ""))
            self.include_only_var.set(bool(preset.get("include_only", False)))
        else:
            self.start_entry.insert(0, ".")

    def pick_subfolder(self):
        root_path = Path(self.parent_app.project_root).resolve()
        selected = filedialog.askdirectory(
            title="Выберите стартовую папку внутри проекта",
            initialdir=str(root_path),
        )
        if not selected:
            return
        sel_path = Path(selected).resolve()
        try:
            rel = sel_path.relative_to(root_path)
            rel_str = "." if str(rel) == "." else rel.as_posix()
            self.start_entry.delete(0, "end")
            self.start_entry.insert(0, rel_str)
            if not self.name_entry.get().strip() and rel_str != ".":
                self.name_entry.insert(0, f"{rel_str}/")
        except ValueError:
            messagebox.showwarning(
                "Вне проекта",
                "Выбранная папка находится за пределами текущего корня проекта.",
                parent=self,
            )

    def on_save(self):
        name = self.name_entry.get().strip()
        start_path = self.start_entry.get().strip().replace("\\", "/") or "."
        patterns = self.patterns_box.get("1.0", "end").strip()
        include_only = self.include_only_var.get()

        if not name:
            messagebox.showwarning("Ошибка", "Укажите название кнопки!", parent=self)
            return

        self.result = {
            "name": name,
            "start_path": start_path,
            "patterns": patterns,
            "include_only": include_only,
        }
        self.destroy()
