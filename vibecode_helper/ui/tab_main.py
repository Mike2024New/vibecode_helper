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
from ..history import HistoryEntry


class MainTabMixin:
    """Логика и интерфейс вкладки «Главная»."""

    def build_main_tab(self):
        self.tab_main.grid_columnconfigure(0, weight=1)
        self.tab_main.grid_rowconfigure(2, weight=1)

        # --- Верхняя строка: Корень + Миникнопка копирования + Поверх ---
        top_frame = ctk.CTkFrame(self.tab_main, fg_color="transparent")
        top_frame.grid(row=0, column=0, padx=8, pady=(4, 4), sticky="ew")

        self.root_label = ctk.CTkLabel(
            top_frame,
            text=f"Корень: {self.get_root_display_text()}",
            text_color=("#2e7d32", "#81c784"),
            font=(self.font_family, 13, "bold"),
        )
        self.root_label.pack(side="left")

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

        # --- Средняя строка: Поле пути + Вставить + Удалить ---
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

        # --- Нижняя панель, разделённая на 2 части: Слева История (откат), Справа Инфо-лог ---
        bottom_split = ctk.CTkFrame(self.tab_main, fg_color="transparent")
        bottom_split.grid(row=2, column=0, padx=8, pady=(4, 6), sticky="nsew")
        bottom_split.grid_columnconfigure(0, weight=1)
        bottom_split.grid_columnconfigure(1, weight=1)
        bottom_split.grid_rowconfigure(1, weight=1)

        # Заголовки колонок
        self.history_header_label = ctk.CTkLabel(
            bottom_split,
            text=f"История изменений (до {self.history_limit}):",
            font=("Arial", 12, "bold"),
            text_color=("gray25", "gray80"),
        )
        self.history_header_label.grid(row=0, column=0, padx=(2, 6), pady=(0, 3), sticky="w")

        ctk.CTkLabel(
            bottom_split,
            text="Инфо-лог:",
            font=("Arial", 12, "bold"),
            text_color=("gray25", "gray80"),
        ).grid(row=0, column=1, padx=(6, 2), pady=(0, 3), sticky="w")

        # Левая панель: скролл-список операций с кнопками "Откатить"
        self.history_scroll = ctk.CTkScrollableFrame(
            bottom_split,
            fg_color=("gray88", "#1e1e1e"),
            corner_radius=6,
        )
        self.history_scroll.grid(row=1, column=0, padx=(0, 5), sticky="nsew")
        self.history_scroll.grid_columnconfigure(0, weight=1)

        # Правая панель: общий инфо-лог
        self.log_box = ctk.CTkTextbox(
            bottom_split,
            font=(self.font_family, max(11, self.font_size - 2)),
            state="disabled",
            corner_radius=6,
        )
        self.log_box.grid(row=1, column=1, padx=(5, 0), sticky="nsew")

        self.render_history_list()

    def render_history_list(self):
        for widget in self.history_scroll.winfo_children():
            widget.destroy()

        if not self.history.entries:
            ctk.CTkLabel(
                self.history_scroll,
                text="Пока нет изменений файлов",
                font=("Consolas", 12),
                text_color=("gray45", "gray60"),
            ).grid(row=0, column=0, pady=24)
            return

        badge_map = {
            "CREATED": ("+", ("#2e7d32", "#81c784")),
            "UPDATED": ("~", ("#1565c0", "#64b5f6")),
            "DELETED": ("-", ("#c62828", "#ef5350")),
        }

        for idx, entry in enumerate(self.history.entries):
            row_card = ctk.CTkFrame(
                self.history_scroll,
                fg_color=("gray95", "#2a2a2a"),
                corner_radius=6,
                border_width=1,
                border_color=("gray78", "#3a3a3a"),
            )
            row_card.grid(row=idx, column=0, padx=2, pady=3, sticky="ew")
            row_card.grid_columnconfigure(1, weight=1)

            symbol, badge_color = badge_map.get(entry.action_type, ("•", ("gray30", "gray70")))

            ctk.CTkLabel(
                row_card,
                text=f"[{symbol}]",
                font=("Consolas", 12, "bold"),
                text_color=badge_color,
                width=26,
            ).grid(row=0, column=0, padx=(6, 2), pady=4)

            display_path = entry.rel_path
            if len(display_path) > 28:
                display_path = "..." + display_path[-25:]

            lbl_color = ("gray55", "gray50") if entry.reverted else ("gray15", "gray90")
            ctk.CTkLabel(
                row_card,
                text=f"{display_path} ({entry.timestamp})",
                font=("Consolas", 11),
                text_color=lbl_color,
                anchor="w",
            ).grid(row=0, column=1, padx=4, pady=4, sticky="ew")

            if entry.reverted:
                ctk.CTkButton(
                    row_card,
                    text="Откачено",
                    width=78,
                    height=24,
                    font=("Arial", 11),
                    fg_color=("gray75", "#383838"),
                    text_color=("gray40", "gray60"),
                    state="disabled",
                ).grid(row=0, column=2, padx=(4, 6), pady=4)
            else:
                ctk.CTkButton(
                    row_card,
                    text="↩ Откатить",
                    width=78,
                    height=24,
                    font=("Arial", 11, "bold"),
                    fg_color="#e65100",
                    hover_color="#bf360c",
                    text_color="white",
                    command=lambda e=entry: self.on_revert_history_entry(e),
                ).grid(row=0, column=2, padx=(4, 6), pady=4)

    def on_revert_history_entry(self, entry: HistoryEntry):
        ok, msg = self.history.revert(entry)
        self.log(msg)
        self.render_history_list()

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

        success, msg, action_type, old_raw = write_code_to_file(
            self.project_root, rel_path_str, clipboard_content
        )
        if success:
            self.path_entry.delete(0, "end")
            self.history.record(
                action_type=action_type,
                project_root=self.project_root,
                rel_path=rel_path_str,
                old_bytes=old_raw,
                summary=msg,
            )
            self.render_history_list()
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

        success, msg, old_raw = delete_file_and_cleanup(
            self.project_root, target_file, rel_path_str
        )
        if success:
            self.path_entry.delete(0, "end")
            self.history.record(
                action_type="DELETED",
                project_root=self.project_root,
                rel_path=rel_path_str,
                old_bytes=old_raw,
                summary=msg,
            )
            self.render_history_list()
        self.log(msg)
