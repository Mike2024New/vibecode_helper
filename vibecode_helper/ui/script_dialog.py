from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk


class ScriptEditorDialog(ctk.CTkToplevel):
    """Модальное окно создания / редактирования плашки скрипта или терминальной команды."""

    def __init__(self, parent, script_item: dict | None = None):
        super().__init__(parent)
        self.parent_app = parent
        self.result: dict | None = None

        is_edit = script_item is not None
        self.title("Редактировать скрипт / команду" if is_edit else "Новый скрипт / команда")
        self.geometry("530x420")
        self.resizable(False, False)

        if getattr(parent, "is_pinned", False):
            self.attributes("-topmost", True)

        self.transient(parent)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Название плашки (например: Docker Build или Сборка EXE):", font=("Arial", 13, "bold")
        ).grid(row=0, column=0, padx=18, pady=(14, 4), sticky="w")

        self.name_entry = ctk.CTkEntry(
            self,
            placeholder_text="Docker Compose Up",
            height=34,
            font=("Consolas", 13),
        )
        self.name_entry.grid(row=1, column=0, padx=18, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(
            self,
            text="Рабочая папка запуска (по умолчанию '.' = корень проекта):",
            font=("Arial", 12, "bold"),
        ).grid(row=2, column=0, padx=18, pady=(2, 4), sticky="w")

        cwd_row = ctk.CTkFrame(self, fg_color="transparent")
        cwd_row.grid(row=3, column=0, padx=18, pady=(0, 10), sticky="ew")
        cwd_row.grid_columnconfigure(0, weight=1)

        self.cwd_entry = ctk.CTkEntry(
            cwd_row,
            placeholder_text=".",
            height=34,
            font=("Consolas", 12),
        )
        self.cwd_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        ctk.CTkButton(
            cwd_row,
            text="📁 Папка",
            width=90,
            height=34,
            command=self._pick_work_dir,
        ).grid(row=0, column=1)

        ctk.CTkLabel(
            self,
            text="Исполняемый файл (необязательно — оставьте пустым для docker, uv, git):",
            font=("Arial", 12, "bold"),
        ).grid(row=4, column=0, padx=18, pady=(2, 4), sticky="w")

        exec_row = ctk.CTkFrame(self, fg_color="transparent")
        exec_row.grid(row=5, column=0, padx=18, pady=(0, 10), sticky="ew")
        exec_row.grid_columnconfigure(0, weight=1)

        self.exec_entry = ctk.CTkEntry(
            exec_row,
            placeholder_text="Пусто = системный PATH (или выберите .exe / .bat / .ps1)",
            height=34,
            font=("Consolas", 12),
        )
        self.exec_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        ctk.CTkButton(
            exec_row,
            text="📁 Файл",
            width=90,
            height=34,
            command=self._pick_exec_file,
        ).grid(row=0, column=1)

        ctk.CTkLabel(
            self,
            text="Команда или аргументы (как в терминале):",
            font=("Arial", 12, "bold"),
        ).grid(row=6, column=0, padx=18, pady=(2, 4), sticky="w")

        self.cmd_entry = ctk.CTkEntry(
            self,
            placeholder_text="docker compose up -d --build",
            height=34,
            font=("Consolas", 12),
        )
        self.cmd_entry.grid(row=7, column=0, padx=18, pady=(0, 14), sticky="ew")

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=8, column=0, padx=18, pady=(0, 14), sticky="e")

        ctk.CTkButton(
            btn_row,
            text="Отмена",
            width=95,
            height=34,
            fg_color=("gray75", "#3a3a3a"),
            hover_color=("gray65", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.destroy,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text="✔ Сохранить",
            width=120,
            height=34,
            font=("Arial", 12, "bold"),
            fg_color="#2e7d32",
            hover_color="#1b5e20",
            command=self._on_save,
        ).pack(side="left")

        if script_item:
            self.name_entry.insert(0, script_item.get("name", ""))
            self.cwd_entry.insert(0, script_item.get("work_dir", "."))
            self.exec_entry.insert(0, script_item.get("executable", ""))
            self.cmd_entry.insert(0, script_item.get("command", ""))
        else:
            self.cwd_entry.insert(0, ".")

    def _to_project_rel(self, selected: str) -> str:
        root_path = Path(self.parent_app.project_root).resolve()
        sel_path = Path(selected).resolve()
        try:
            rel = sel_path.relative_to(root_path)
            return "." if str(rel) == "." else rel.as_posix()
        except ValueError:
            return str(sel_path)

    def _pick_work_dir(self):
        selected = filedialog.askdirectory(
            title="Выберите рабочую папку скрипта",
            initialdir=self.parent_app.project_root,
        )
        if not selected:
            return
        self.cwd_entry.delete(0, "end")
        self.cwd_entry.insert(0, self._to_project_rel(selected))

    def _pick_exec_file(self):
        selected = filedialog.askopenfilename(
            title="Выберите исполняемый файл (.exe, .bat, .ps1, .py)",
            initialdir=self.parent_app.project_root,
        )
        if not selected:
            return
        rel = self._to_project_rel(selected)
        self.exec_entry.delete(0, "end")
        self.exec_entry.insert(0, rel)
        if not self.name_entry.get().strip():
            self.name_entry.insert(0, Path(rel).stem)

    def _on_save(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Ошибка", "Укажите название плашки!", parent=self)
            return

        work_dir = self.cwd_entry.get().strip().replace("\\", "/") or "."
        executable = self.exec_entry.get().strip()
        command = self.cmd_entry.get().strip()
        if not executable and not command:
            messagebox.showwarning(
                "Ошибка", "Укажите команду терминала или выберите исполняемый файл!", parent=self
            )
            return

        self.result = {
            "name": name,
            "work_dir": work_dir,
            "executable": executable,
            "command": command,
            "selected": False,
        }
        self.destroy()
