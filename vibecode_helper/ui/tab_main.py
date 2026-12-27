import customtkinter as ctk

from ..history import HistoryEntry
from .history_card import create_history_row
from .main_actions import (
    execute_delete_file,
    execute_paste_code,
    fill_path_from_clipboard,
)


class MainTabMixin:
    """Логика и интерфейс вкладки «Главная»."""

    def build_main_tab(self):
        self.tab_main.grid_columnconfigure(0, weight=1)
        self.tab_main.grid_rowconfigure(2, weight=1)

        # --- Верхняя строка: Корень + Копировать + Пакет + Авто-ловушка + Мини + Поверх ---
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
            text="📌",
            width=34,
            height=30,
            font=("Arial", 14),
            fg_color=("gray78", "#3a3a3a"),
            hover_color=("gray68", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.toggle_pin,
        )
        self.pin_btn.pack(side="right")

        self.compact_btn = ctk.CTkButton(
            top_frame,
            text="🗕",
            width=34,
            height=30,
            font=("Arial", 14),
            fg_color=("gray78", "#3a3a3a"),
            hover_color=("gray68", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.toggle_compact_mode,
        )
        self.compact_btn.pack(side="right", padx=(0, 6))

        self.auto_watch_btn = ctk.CTkButton(
            top_frame,
            text="⚡",
            width=34,
            height=30,
            font=("Arial", 14),
            fg_color=("gray78", "#3a3a3a"),
            hover_color=("gray68", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.toggle_auto_watch,
        )
        self.auto_watch_btn.pack(side="right", padx=(0, 6))

        self.batch_mode_btn = ctk.CTkButton(
            top_frame,
            text="📦",
            width=34,
            height=30,
            font=("Arial", 14),
            fg_color=("gray78", "#3a3a3a"),
            hover_color=("gray68", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.toggle_batch_mode,
        )
        self.batch_mode_btn.pack(side="right", padx=(0, 6))

        self.entry_hint_label = ctk.CTkLabel(
            top_frame,
            text="",
            text_color=("#d84315", "#ffb74d"),
            font=("Consolas", 12, "bold"),
        )
        self.entry_hint_label.pack(side="right", padx=10)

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
        self.path_entry.bind("<Return>", lambda _event: self.paste_code_to_file())

        self.main_paste_btn = ctk.CTkButton(
            mid_frame,
            text="Вставить",
            width=105,
            height=42,
            font=("Arial", 14, "bold"),
            fg_color="#1F6AA5",
            hover_color="#144870",
            command=self.paste_code_to_file,
        )
        self.main_paste_btn.grid(row=0, column=1, padx=(0, 8))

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

        # --- Нижняя панель: Слева История (откат), Справа Инфо-лог ---
        bottom_split = ctk.CTkFrame(self.tab_main, fg_color="transparent")
        bottom_split.grid(row=2, column=0, padx=8, pady=(4, 6), sticky="nsew")
        bottom_split.grid_columnconfigure(0, weight=1)
        bottom_split.grid_columnconfigure(1, weight=1)
        bottom_split.grid_rowconfigure(1, weight=1)

        hist_header_row = ctk.CTkFrame(bottom_split, fg_color="transparent")
        hist_header_row.grid(row=0, column=0, padx=(2, 5), pady=(0, 3), sticky="ew")

        self.history_header_label = ctk.CTkLabel(
            hist_header_row,
            text=f"История изменений (до {self.history_limit}):",
            font=("Arial", 12, "bold"),
            text_color=("gray25", "gray80"),
        )
        self.history_header_label.pack(side="left")

        ctk.CTkButton(
            hist_header_row,
            text="🧹",
            width=26,
            height=22,
            font=("Arial", 12),
            fg_color=("gray78", "#3a3a3a"),
            hover_color=("gray68", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.clear_history_list,
        ).pack(side="right")

        log_header_row = ctk.CTkFrame(bottom_split, fg_color="transparent")
        log_header_row.grid(row=0, column=1, padx=(5, 2), pady=(0, 3), sticky="ew")

        ctk.CTkLabel(
            log_header_row,
            text="Инфо-лог:",
            font=("Arial", 12, "bold"),
            text_color=("gray25", "gray80"),
        ).pack(side="left")

        ctk.CTkButton(
            log_header_row,
            text="🧹",
            width=26,
            height=22,
            font=("Arial", 12),
            fg_color=("gray78", "#3a3a3a"),
            hover_color=("gray68", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.clear_info_log,
        ).pack(side="right")

        self.history_scroll = ctk.CTkScrollableFrame(
            bottom_split,
            fg_color=("gray88", "#1e1e1e"),
            corner_radius=6,
        )
        self.history_scroll.grid(row=1, column=0, padx=(0, 5), sticky="nsew")
        self.history_scroll.grid_columnconfigure(0, weight=1)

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

        for idx, entry in enumerate(self.history.entries):
            create_history_row(
                parent=self.history_scroll,
                row_idx=idx,
                entry=entry,
                on_revert=self.on_revert_history_entry,
            )

    def clear_history_list(self):
        if not self.history.entries:
            return
        self.history.clear()
        self.render_history_list()
        self.log("[INFO] Список истории изменений очищен.")

    def clear_info_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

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

    def on_entry_click(self, _event):
        fill_path_from_clipboard(self)

    def paste_code_to_file(self):
        execute_paste_code(self)

    def delete_target_file(self):
        execute_delete_file(self)