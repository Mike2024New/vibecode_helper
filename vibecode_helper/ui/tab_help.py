import customtkinter as ctk

from .help_content import HELP_SECTIONS, format_help_for_ai
from .help_widgets import build_help_tab_layout, create_help_section_card


class HelpTabMixin:
    """Логика и интерфейс вкладки «⁸ 📖 Справочник» с раскрывающимся деревом разделов."""

    def build_help_tab(self):
        self._help_expanded_ids: set[str] = {"quickstart"}
        self._help_search_query = ""
        build_help_tab_layout(self)
        self.render_help_tree()

    def _on_help_search_changed(self, _event=None):
        query = self.help_search_entry.get().strip().lower()
        if query == self._help_search_query:
            return
        self._help_search_query = query
        self.render_help_tree()

    def clear_help_search(self):
        if hasattr(self, "help_search_entry") and self.help_search_entry.winfo_exists():
            self.help_search_entry.delete(0, "end")
        if self._help_search_query:
            self._help_search_query = ""
            self.render_help_tree()

    def toggle_help_section(self, section_id: str):
        if section_id in self._help_expanded_ids:
            self._help_expanded_ids.remove(section_id)
        else:
            self._help_expanded_ids.add(section_id)
        self.render_help_tree()

    def expand_all_help_sections(self):
        self._help_expanded_ids = {s["id"] for s in HELP_SECTIONS}
        self.render_help_tree()

    def collapse_all_help_sections(self):
        self._help_expanded_ids.clear()
        self.render_help_tree()

    def _show_help_copied_status(self, text: str):
        if hasattr(self, "help_status_label") and self.help_status_label.winfo_exists():
            self.help_status_label.configure(text=text)
            self.after(3000, lambda: self.help_status_label.configure(text=""))

    def copy_single_help_section(self, section: dict[str, str]):
        payload = format_help_for_ai([section])
        self.clipboard_clear()
        self.clipboard_append(payload)
        self.update()
        self._show_help_copied_status(f"✔ Раздел скопирован: {section['title'][:28]}...")
        self.log(f"[СПРАВОЧНИК] Скопирован раздел «{section['title']}» для ИИ.")

    def copy_full_help_for_ai(self):
        payload = format_help_for_ai(HELP_SECTIONS)
        self.clipboard_clear()
        self.clipboard_append(payload)
        self.update()
        self._show_help_copied_status("✔ Весь справочник скопирован для ИИ")
        self.log("[СПРАВОЧНИК] Полный справочник скопирован в буфер для отправки ИИ.")

    def render_help_tree(self):
        for child in self.help_scroll.winfo_children():
            child.destroy()

        query = self._help_search_query
        filtered = [
            sec
            for sec in HELP_SECTIONS
            if not query or query in sec["title"].lower() or query in sec["body"].lower()
        ]

        if not filtered:
            ctk.CTkLabel(
                self.help_scroll,
                text=f"По запросу «{query}» разделов не найдено.",
                font=("Arial", 13),
                text_color=("gray40", "gray65"),
            ).grid(row=0, column=0, pady=24)
            return

        cur_font_family = getattr(self, "font_family", "Consolas")
        cur_font_size = int(getattr(self, "font_size", 15))

        for row_idx, sec in enumerate(filtered):
            sec_id = sec["id"]
            is_open = bool(query) or (sec_id in self._help_expanded_ids)
            create_help_section_card(
                parent=self.help_scroll,
                row_idx=row_idx,
                sec=sec,
                is_open=is_open,
                on_toggle=self.toggle_help_section,
                on_copy_section=self.copy_single_help_section,
                font_family=cur_font_family,
                font_size=cur_font_size,
            )
