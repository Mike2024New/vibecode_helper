import customtkinter as ctk
from loguru import logger

from .prompt_card import create_prompt_card, format_selected_prompts
from .prompt_dialog import PromptEditorDialog
from .tooltips import attach_tooltip


class PromptsTabMixin:
    """Логика и интерфейс вкладки «💬 Промпты»."""

    def build_prompts_tab(self):
        self.tab_prompts.grid_columnconfigure(0, weight=1)
        self.tab_prompts.grid_rowconfigure(1, weight=1)

        # Верхняя панель управления
        header_row = ctk.CTkFrame(self.tab_prompts, fg_color="transparent")
        header_row.grid(row=0, column=0, padx=8, pady=(4, 6), sticky="ew")

        ctk.CTkLabel(
            header_row,
            text="Мини-промпты (отметьте нужные для копирования):",
            font=("Arial", 13, "bold"),
        ).pack(side="left")

        add_prompt_btn = ctk.CTkButton(
            header_row,
            text="➕ Добавить",
            width=115,
            height=30,
            font=("Arial", 12, "bold"),
            fg_color="#2e7d32",
            hover_color="#1b5e20",
            command=self.open_add_prompt_dialog,
        )
        add_prompt_btn.pack(side="right", padx=(6, 0))
        attach_tooltip(add_prompt_btn, "Создать новый пользовательский мини-промпт")

        self.copy_prompts_btn = ctk.CTkButton(
            header_row,
            text="📋 Скопировать выбранные",
            width=195,
            height=30,
            font=("Arial", 12, "bold"),
            fg_color="#1565C0",
            hover_color="#0D47A1",
            command=self.copy_selected_prompts,
        )
        self.copy_prompts_btn.pack(side="right")
        attach_tooltip(
            self.copy_prompts_btn,
            "Скопировать все отмеченные галочкой промпты единым блоком в буфер обмена",
        )

        # Список плашек промптов
        self.prompts_scroll = ctk.CTkScrollableFrame(
            self.tab_prompts,
            fg_color=("gray88", "#1e1e1e"),
            corner_radius=8,
        )
        self.prompts_scroll.grid(row=1, column=0, padx=8, pady=(0, 6), sticky="nsew")
        self.prompts_scroll.grid_columnconfigure(0, weight=1)

        # Нижняя строка подсказки / статуса
        footer_row = ctk.CTkFrame(self.tab_prompts, fg_color="transparent")
        footer_row.grid(row=2, column=0, padx=8, pady=(0, 4), sticky="ew")

        ctk.CTkLabel(
            footer_row,
            text="ℹ Системный промпт защищён от удаления (при необходимости правка в presets.json).",
            font=("Arial", 11),
            text_color=("gray40", "gray60"),
        ).pack(side="left")

        self.prompts_status_label = ctk.CTkLabel(
            footer_row,
            text="",
            font=("Consolas", 12, "bold"),
            text_color=("#2e7d32", "#81c784"),
        )
        self.prompts_status_label.pack(side="right")

        self.render_prompt_cards()

    def render_prompt_cards(self):
        for widget in self.prompts_scroll.winfo_children():
            widget.destroy()

        for idx, item in enumerate(self.prompts):
            create_prompt_card(
                parent=self.prompts_scroll,
                row_idx=idx,
                prompt_item=item,
                on_toggle=self.toggle_prompt_enabled,
                on_edit_or_view=self.open_edit_or_view_prompt_dialog,
                on_delete=self.delete_prompt_item,
            )

        self._update_copy_prompts_btn_counter()

    def _update_copy_prompts_btn_counter(self):
        count = sum(1 for p in self.prompts if p.get("enabled", True))
        self.copy_prompts_btn.configure(text=f"📋 Скопировать ({count})")

    def toggle_prompt_enabled(self, index: int, enabled: bool):
        self.prompts[index]["enabled"] = enabled
        self.save_presets_config()
        self._update_copy_prompts_btn_counter()

    def open_add_prompt_dialog(self):
        dlg = PromptEditorDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            self.prompts.append(dlg.result)
            self.save_presets_config()
            self.render_prompt_cards()
            self.log(f"[ПРОМПТЫ] Добавлен мини-промпт: {dlg.result['name']}")

    def open_edit_or_view_prompt_dialog(self, index: int):
        target = self.prompts[index]
        dlg = PromptEditorDialog(self, prompt_item=target)
        self.wait_window(dlg)
        if dlg.result and not target.get("is_system"):
            dlg.result["enabled"] = target.get("enabled", True)
            self.prompts[index] = dlg.result
            self.save_presets_config()
            self.render_prompt_cards()
            self.log(f"[ПРОМПТЫ] Обновлён мини-промпт: {dlg.result['name']}")

    def delete_prompt_item(self, index: int):
        target = self.prompts[index]
        if target.get("is_system"):
            return
        name = target.get("name", "")
        self.prompts.pop(index)
        self.save_presets_config()
        self.render_prompt_cards()
        self.log(f"[ПРОМПТЫ] Удалён мини-промпт: {name}")

    def copy_selected_prompts(self):
        payload, count = format_selected_prompts(self.prompts)
        if count == 0:
            self.prompts_status_label.configure(
                text="⚠ Не выбрано ни одного промпта",
                text_color=("#c62828", "#ef5350"),
            )
            self.after(2500, lambda: self.prompts_status_label.configure(text=""))
            return

        self.clipboard_clear()
        self.clipboard_append(payload)
        self.update()

        self.prompts_status_label.configure(
            text=f"✔ Скопировано промптов: {count}",
            text_color=("#2e7d32", "#81c784"),
        )
        self.after(3500, lambda: self.prompts_status_label.configure(text=""))
        self.log(f"[ПРОМПТЫ] В буфер скопировано активных промптов: {count}")
        logger.info(f"PROMPTS_COPIED | count={count} | chars={len(payload)}")
