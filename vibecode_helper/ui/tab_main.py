from tkinter import messagebox
import customtkinter as ctk
from loguru import logger

from ..file_ops import (
    clean_relative_path,
    delete_file_and_cleanup,
    is_clipboard_just_path,
    looks_like_file_path,
    resolve_safe_target,
    write_code_to_file,
)


class MainTabMixin:
    """Логика и интерфейс вкладки «Главная»."""

    def build_main_tab(self):
        self.tab_main.grid_columnconfigure(0, weight=1)
        self.tab_main.grid_rowconfigure(2, weight=1)

        top_frame = ctk.CTkFrame(self.tab_main, fg_color="transparent")
        top_frame.grid(row=0, column=0, padx=8, pady=(4, 4), sticky="ew")

        self.root_label = ctk.CTkLabel(
            top_frame,
            text=f"Корень: {self.get_root_display_text()}",
            text_color=("#2e7d32", "#81c784"),
            font=(self.font_family, 13, "bold"),
        )
        self.root_label.pack(side="left")

        # Миникнопка копирования полного пути корня
        self.copy_root_btn = ctk.CTkButton(
            top_frame,
            text="📋",
            width=28,
            height=26,
            font=("Arial", 13),
            fg_color=("gray78", "#3a3a3a"),
            hover_color=("gray68", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.copy_project_root,
        )
        self.copy_root_btn.pack(side="left", padx=(8, 0))

        self.pin_btn = ctk.CTkButton(
            top_frame,
            text="📌 Поверх",
            width=110,
            height=30,
            font=("Arial", 13),
            fg_color=("gray78", "#3a3a3a"),
            hover_color=("gray68", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.toggle_pin,
        )
        self.pin_btn.pack(side="right")

        self.entry_hint_label = ctk.CTkLabel(
            top_frame,
            text="",
            text_color=("#d84315", "#ffb74d"),
            font=("Consolas", 12, "bold"),
        )
        self.entry_hint_label.pack(side="right", padx=12)

        mid_frame = ctk.CTkFrame(self.tab_main, fg_color="transparent")
        mid_frame.grid(row=1, column=0, padx=8, pady=6, sticky="ew")
        mid_frame.grid_columnconfigure(0, weight=1)

        self.path_entry = ctk.CTkEntry(
            mid_frame,
            placeholder_text="Кликни сюда — путь подставится сам...",
            height=42,
            font=(self.font_family, self.font_size),
        )
        self.path_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        self.path_entry.bind("<Button-1>", self.on_entry_click)
        self.path_entry.bind("<Return>", lambda event: self.paste_code_to_file())

        ctk.CTkButton(
            mid_frame,
            text="Вставить",
            width=105,
            height=42,
            font=("Arial", 14, "bold"),
            command=self.paste_code_to_file,
        ).grid(row=0, column=1, padx=(0, 8))

        ctk.CTkButton(
            mid_frame,
            text="Удалить",
            width=95,
            height=42,
            font=("Arial", 14, "bold"),
            fg_color="#b71c1c",
            hover_color="#7f0000",
            command=self.delete_target_file,
        ).grid(row=0, column=2)

        self.log_box = ctk.CTkTextbox(
            self.tab_main,
            font=(self.font_family, self.font_size - 1),
            state="disabled",
        )
        self.log_box.grid(row=2, column=0, padx=8, pady=(6, 6), sticky="nsew")

    def copy_project_root(self):
        self.clipboard_clear()
        self.clipboard_append(self.project_root)
        self.update()
        self.copy_root_btn.configure(text="✔")
        self.after(1500, lambda: self.copy_root_btn.configure(text="📋"))
        self.log(f"[INFO] Путь корня скопирован в буфер: {self.project_root}")

    def show_entry_hint(self, text: str, duration_ms: int = 2500):
        if self._hint_after_id is not None:
            self.after_cancel(self._hint_after_id)
        self.entry_hint_label.configure(text=text)
        self._hint_after_id = self.after(
            duration_ms, lambda: self.entry_hint_label.configure(text="")
        )

    def on_entry_click(self, event):
        try:
            clip = self.clipboard_get()
        except Exception:
            self.show_entry_hint("⚠ Нет пути в буфере")
            return

        lines = [line for line in clip.strip().splitlines() if line.strip()]
        if len(lines) != 1:
            self.show_entry_hint("⚠ Нет пути в буфере")
            return

        cleaned = clean_relative_path(lines[0])
        if looks_like_file_path(cleaned):
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, cleaned)
            self.entry_hint_label.configure(text="")
        else:
            self.show_entry_hint("⚠ Нет пути в буфере")

    def paste_code_to_file(self):
        rel_path_str = clean_relative_path(self.path_entry.get())
        if not rel_path_str:
            self.log("[ОШИБКА] Поле пути пустое!")
            return

        try:
            clipboard_content = self.clipboard_get()
        except Exception:
            self.log("[ОШИБКА] Буфер обмена пуст или содержит не текст.")
            return

        if not clipboard_content.strip():
            self.log("[ОШИБКА] В буфере обмена только пробелы.")
            return

        clipboard_content = clipboard_content.replace("\r\n", "\n")

        if is_clipboard_just_path(clipboard_content, rel_path_str):
            self.log("[ОШИБКА] В буфере обмена сейчас путь, а не код! Скопируй код файла.")
            logger.warning(f"Попытка вставки пути вместо кода для файла: {rel_path_str}")
            return

        success, msg = write_code_to_file(self.project_root, rel_path_str, clipboard_content)
        if success:
            self.path_entry.delete(0, "end")
        self.log(msg)

    def delete_target_file(self):
        rel_path_str = clean_relative_path(self.path_entry.get())
        if not rel_path_str:
            self.log("[ОШИБКА] Укажите путь к файлу для удаления!")
            return

        target_file = resolve_safe_target(self.project_root, rel_path_str)
        if not target_file:
            self.log("[ОШИБКА] Путь выходит за пределы папки проекта!")
            return

        if not target_file.exists() or not target_file.is_file():
            self.log(f"[ОШИБКА] Файл не найден: {rel_path_str}")
            logger.warning(f"Попытка удаления несуществующего файла: {rel_path_str}")
            return

        if self.is_pinned:
            self.attributes("-topmost", False)

        confirm = messagebox.askyesno(
            title="Подтверждение удаления",
            message=f"Точно ли удалить файл?\n\n{rel_path_str}",
            icon="warning",
        )

        if self.is_pinned:
            self.attributes("-topmost", True)

        if not confirm:
            self.log(f"[ОТМЕНА] Удаление отменено: {rel_path_str}")
            return

        success, msg = delete_file_and_cleanup(self.project_root, target_file, rel_path_str)
        if success:
            self.path_entry.delete(0, "end")
        self.log(msg)
