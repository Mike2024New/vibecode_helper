import re
from pathlib import Path
from tkinter import filedialog
from loguru import logger


class WindowModesMixin:
    """Управление режимами окна (пакетный, компактный, поверх всех окон), шрифтами и корнем."""

    def toggle_batch_mode(self):
        """Переключает пакетный режим разбора нескольких файлов из одного буфера."""
        self.is_batch_mode = not self.is_batch_mode

        if self.is_batch_mode:
            btn_kwargs = {
                "fg_color": "#6a1b9a",
                "hover_color": "#4a148c",
                "text_color": "white",
            }
            self.path_entry.configure(
                placeholder_text="Пакетный режим 📦 — вставка сразу всех блоков из буфера..."
            )
            self.log("[INFO] Включён пакетный режим (мульти-вставка всех тегов из буфера).")
        else:
            btn_kwargs = {
                "fg_color": ("gray78", "#3a3a3a"),
                "hover_color": ("gray68", "#4a4a4a"),
                "text_color": ("gray10", "white"),
            }
            self.path_entry.configure(
                placeholder_text="Кликни сюда — путь подставится сам..."
            )
            self.log("[INFO] Пакетный режим выключен (обычная вставка одного файла).")

        if hasattr(self, "batch_mode_btn"):
            self.batch_mode_btn.configure(**btn_kwargs)
        if hasattr(self, "mini_batch_btn"):
            self.mini_batch_btn.configure(**btn_kwargs)

    def toggle_compact_mode(self):
        """Переключает окно между полным видом и компактной плашкой «Вставить»."""
        if not self.is_compact_mode:
            self._full_geometry_backup = self.geometry()
            self.is_compact_mode = True
            self.tabview.grid_remove()
            self.mini_frame.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
            self.minsize(310, 102)

            match = re.match(r"^\d+x\d+\+(-?\d+)\+(-?\d+)$", self._full_geometry_backup or "")
            if match:
                x, y = match.groups()
                self.geometry(f"370x110+{x}+{y}")
            else:
                self.geometry("370x110")
            self.log("[INFO] Включён компактный мини-режим.")
        else:
            self.is_compact_mode = False
            self.mini_frame.grid_remove()
            self.tabview.grid(row=0, column=0, padx=12, pady=(6, 12), sticky="nsew")
            self.minsize(720, 400)

            if self._full_geometry_backup:
                self.geometry(self._full_geometry_backup)
            else:
                self.geometry("820x460")
            self.log("[INFO] Возврат в полный режим.")

    def toggle_pin(self):
        self.is_pinned = not self.is_pinned
        self.attributes("-topmost", self.is_pinned)

        if self.is_pinned:
            btn_kwargs = {
                "fg_color": "#2e7d32",
                "hover_color": "#1b5e20",
                "text_color": "white",
            }
            self.log("[INFO] Окно закреплено поверх всех окон.")
        else:
            btn_kwargs = {
                "fg_color": ("gray78", "#3a3a3a"),
                "hover_color": ("gray68", "#4a4a4a"),
                "text_color": ("gray10", "white"),
            }
            self.log("[INFO] Закрепление окна снято.")

        self.pin_btn.configure(**btn_kwargs)
        if hasattr(self, "mini_pin_btn"):
            self.mini_pin_btn.configure(**btn_kwargs)

    def change_font_family(self, new_family: str):
        self.font_family = new_family
        self.apply_fonts()
        self.save_presets_config()

    def change_font_size(self, value: float):
        self.font_size = int(round(value))
        self.font_size_label.configure(text=f"{self.font_size} px")
        self.apply_fonts()
        self.save_presets_config()

    def apply_fonts(self):
        self.path_entry.configure(font=(self.font_family, self.font_size))
        small_font = (self.font_family, max(11, self.font_size - 2))
        self.log_box.configure(font=small_font)
        self.token_textbox.configure(font=small_font)

    def get_root_display_text(self) -> str:
        if len(self.project_root) > 45:
            return f"...{self.project_root[-42:]}"
        return self.project_root

    def select_project_root(self):
        if self.is_pinned:
            self.attributes("-topmost", False)

        folder = filedialog.askdirectory(
            title="Выберите временный корень проекта (только для этой сессии)",
            initialdir=self.project_root,
        )

        if self.is_pinned:
            self.attributes("-topmost", True)

        if folder:
            self.project_root = str(Path(folder).resolve())
            self.root_label.configure(text=f"Корень: {self.get_root_display_text()}")
            self.settings_root_label.configure(text=self.project_root)
            self.log(f"[СЕССИЯ] Временный корень изменён: {self.project_root}")
            logger.info(f"Пользователь временно сменил корень проекта на: {self.project_root}")
            self.sync_gitignore()
