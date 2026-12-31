from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk


class TestProfileDialog(ctk.CTkToplevel):
    """Модальное окно создания или редактирования профиля запуска тестов (.venv + папка)."""

    __test__ = False

    def __init__(self, parent, profile: dict | None = None):
        super().__init__(parent)
        self.parent_app = parent
        self.result: dict | None = None

        is_edit = profile is not None
        self.title("Редактировать профиль тестов" if is_edit else "Новый профиль тестов")
        self.geometry("520x395")
        self.resizable(False, False)

        if getattr(parent, "is_pinned", False):
            self.attributes("-topmost", True)

        self.transient(parent)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Название профиля (например: Backend или E2E):", font=("Arial", 13, "bold")
        ).grid(row=0, column=0, padx=18, pady=(14, 4), sticky="w")

        self.name_entry = ctk.CTkEntry(
            self,
            placeholder_text="Backend",
            height=34,
            font=("Consolas", 13),
        )
        self.name_entry.grid(row=1, column=0, padx=18, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(
            self,
            text="Рабочая папка тестов (относительно корня, например backend или e2e):",
            font=("Arial", 12, "bold"),
        ).grid(row=2, column=0, padx=18, pady=(2, 4), sticky="w")

        cwd_row = ctk.CTkFrame(self, fg_color="transparent")
        cwd_row.grid(row=3, column=0, padx=18, pady=(0, 10), sticky="ew")
        cwd_row.grid_columnconfigure(0, weight=1)

        self.cwd_entry = ctk.CTkEntry(
            cwd_row,
            placeholder_text="backend",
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
            text="Путь к папке .venv (оставьте пустым для автопоиска внутри папки выше):",
            font=("Arial", 12, "bold"),
        ).grid(row=4, column=0, padx=18, pady=(2, 4), sticky="w")

        venv_row = ctk.CTkFrame(self, fg_color="transparent")
        venv_row.grid(row=5, column=0, padx=18, pady=(0, 10), sticky="ew")
        venv_row.grid_columnconfigure(0, weight=1)

        self.venv_entry = ctk.CTkEntry(
            venv_row,
            placeholder_text="backend/.venv (необязательно)",
            height=34,
            font=("Consolas", 12),
        )
        self.venv_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        ctk.CTkButton(
            venv_row,
            text="📁 .venv",
            width=90,
            height=34,
            command=self._pick_venv_dir,
        ).grid(row=0, column=1)

        ctk.CTkLabel(
            self,
            text="Аргументы pytest (например: -v или tests -v -x):",
            font=("Arial", 12, "bold"),
        ).grid(row=6, column=0, padx=18, pady=(2, 4), sticky="w")

        self.args_entry = ctk.CTkEntry(
            self,
            placeholder_text="-v",
            height=34,
            font=("Consolas", 12),
        )
        self.args_entry.grid(row=7, column=0, padx=18, pady=(0, 14), sticky="ew")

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

        if profile:
            self.name_entry.insert(0, profile.get("name", ""))
            self.cwd_entry.insert(0, profile.get("work_dir", "."))
            self.venv_entry.insert(0, profile.get("venv_path", ""))
            self.args_entry.insert(0, profile.get("pytest_args", "-v"))
        else:
            self.cwd_entry.insert(0, ".")
            self.args_entry.insert(0, "-v")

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
            title="Выберите рабочую папку тестов",
            initialdir=self.parent_app.project_root,
        )
        if not selected:
            return
        rel = self._to_project_rel(selected)
        self.cwd_entry.delete(0, "end")
        self.cwd_entry.insert(0, rel)
        if not self.name_entry.get().strip() and rel != ".":
            self.name_entry.insert(0, Path(rel).name)

    def _pick_venv_dir(self):
        selected = filedialog.askdirectory(
            title="Выберите папку виртуального окружения (.venv)",
            initialdir=self.parent_app.project_root,
        )
        if not selected:
            return
        rel = self._to_project_rel(selected)
        self.venv_entry.delete(0, "end")
        self.venv_entry.insert(0, rel)

    def _on_save(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Ошибка", "Укажите название профиля тестов!", parent=self)
            return

        work_dir = self.cwd_entry.get().strip().replace("\\", "/") or "."
        venv_path = self.venv_entry.get().strip().replace("\\", "/")
        pytest_args = self.args_entry.get().strip() or "-v"

        self.result = {
            "name": name,
            "work_dir": work_dir,
            "venv_path": venv_path,
            "pytest_args": pytest_args,
        }
        self.destroy()
