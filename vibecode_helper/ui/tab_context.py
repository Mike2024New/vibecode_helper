import fnmatch
import customtkinter as ctk

from .context_actions import compute_presets_stats_async
from .context_card import create_preset_card
from .context_groups import ContextGroupTagsMixin
from .context_preset_ops import ContextPresetOpsMixin
from .context_widgets import build_context_tab_layout


def matches_preset_name_query(preset_name: str, raw_query: str) -> bool:
    """Проверяет совпадение названия плашки с поисковым запросом (поддерживает * и ?)."""
    query = (raw_query or "").strip().lower()
    if not query:
        return True

    target = (preset_name or "").strip().lower()
    if "*" in query or "?" in query:
        pattern = query if (query.startswith("*") or query.endswith("*")) else f"*{query}*"
        return fnmatch.fnmatchcase(target, pattern)

    return query in target


class ContextTabMixin(ContextGroupTagsMixin, ContextPresetOpsMixin):
    """Логика рендера, поиска и статистики вкладки «📦 Контекст»."""

    def build_context_tab(self):
        self._stats_generation = 0
        self._stats_debounce_after_id = None
        self._preset_search_query = ""
        self.preset_stat_labels: list[ctk.CTkLabel] = []
        build_context_tab_layout(self)
        self.render_preset_cards()

    def on_preset_search_changed(self, _event=None):
        new_query = (
            self.preset_search_entry.get().strip()
            if hasattr(self, "preset_search_entry")
            else ""
        )
        if new_query == getattr(self, "_preset_search_query", ""):
            return
        self._preset_search_query = new_query
        self.render_preset_cards()

    def clear_preset_search(self):
        if hasattr(self, "preset_search_entry") and self.preset_search_entry.winfo_exists():
            self.preset_search_entry.delete(0, "end")
        if getattr(self, "_preset_search_query", "") != "":
            self._preset_search_query = ""
            self.render_preset_cards()

    def _update_group_buttons_counter(self):
        selected_count = sum(1 for p in self.presets if p.get("selected", False))
        self.group_copy_text_btn.configure(text=f"📋 Текст ({selected_count})")
        self.group_copy_file_btn.configure(text=f"📄 Файл ({selected_count})")

        for btn_attr in ("save_group_tag_btn", "clear_selection_btn"):
            btn = getattr(self, btn_attr, None)
            if btn is not None and btn.winfo_exists():
                if selected_count > 0:
                    if not btn.winfo_ismapped():
                        btn.pack(side="left", padx=(0, 6))
                else:
                    if btn.winfo_ismapped():
                        btn.pack_forget()

        self.render_preset_group_tags()

    def toggle_preset_selected(self, index: int, selected: bool):
        self.presets[index]["selected"] = selected
        self.save_presets_config()
        self._update_group_buttons_counter()
        self.refresh_all_presets_stats(debounced=True)

    def clear_all_preset_selections(self):
        """Снимает галочки со всех плашек при покидании вкладки «📦 Контекст»."""
        if not any(p.get("selected", False) for p in self.presets):
            return
        for preset in self.presets:
            preset["selected"] = False
        self.save_presets_config()
        self.render_preset_cards()

    def on_toggle_include_prompts(self):
        self.include_prompts_in_context = bool(self.include_prompts_var.get())
        self.save_presets_config()
        state_lbl = "включено" if self.include_prompts_in_context else "выключено"
        self.log(f"[КОНТЕКСТ] Подмешивание активных промптов: {state_lbl}.")
        self.refresh_all_presets_stats(debounced=True)

    def render_preset_cards(self):
        for widget in self.presets_scroll.winfo_children():
            widget.destroy()

        self.preset_stat_labels = [None] * len(self.presets)  # type: ignore[list-item]
        self._update_group_buttons_counter()

        if not self.presets:
            ctk.CTkLabel(
                self.presets_scroll,
                text="Нет шаблонов. Нажмите «➕ Добавить», чтобы создать первый.",
                text_color=("gray40", "gray65"),
                font=("Arial", 13),
            ).grid(row=0, column=0, pady=25)
            self.group_sum_label.configure(
                text="Группа не выбрана (отметьте плашки галочкой)",
                text_color=("gray40", "gray65"),
            )
            return

        query = getattr(self, "_preset_search_query", "")
        visible_items = [
            (real_idx, preset)
            for real_idx, preset in enumerate(self.presets)
            if matches_preset_name_query(preset.get("name", ""), query)
        ]

        if not visible_items:
            ctk.CTkLabel(
                self.presets_scroll,
                text=f"По запросу «{query}» шаблонов не найдено.",
                text_color=("gray40", "gray65"),
                font=("Arial", 13),
            ).grid(row=0, column=0, pady=25)
            self.refresh_all_presets_stats(debounced=False)
            return

        for visible_row, (real_idx, preset) in enumerate(visible_items):
            stat_lbl = create_preset_card(
                parent=self.presets_scroll,
                row_idx=visible_row,
                preset=preset,
                on_toggle_select=lambda _r, sel, i=real_idx: self.toggle_preset_selected(i, sel),
                on_analyze=self.open_preset_in_token_analyzer,
                on_copy_text=lambda p: self.copy_context_by_preset(p, as_file=False),
                on_copy_file=lambda p: self.copy_context_by_preset(p, as_file=True),
                on_edit=lambda _r, i=real_idx: self.open_edit_preset_dialog(i),
                on_delete=lambda _r, i=real_idx: self.delete_preset(i),
            )
            self.preset_stat_labels[real_idx] = stat_lbl

        self.refresh_all_presets_stats(debounced=False)

    def refresh_all_presets_stats(self, debounced: bool = False):
        """Запускает фоновый пересчёт статистики для всех плашек и суммы выбранных."""
        if not self.presets or not self.preset_stat_labels:
            return

        if getattr(self, "_stats_debounce_after_id", None) is not None:
            self.after_cancel(self._stats_debounce_after_id)
            self._stats_debounce_after_id = None

        self._stats_generation += 1
        for lbl in self.preset_stat_labels:
            if lbl is not None and lbl.winfo_exists():
                lbl.configure(text="⏳ расчёт...", text_color=("gray40", "gray65"))

        if any(p.get("selected", False) for p in self.presets):
            self.group_sum_label.configure(
                text="⏳ расчёт суммы группы...", text_color=("gray40", "gray65")
            )
        else:
            self.group_sum_label.configure(
                text="Группа не выбрана (отметьте плашки галочкой)",
                text_color=("gray40", "gray65"),
            )

        if debounced:
            gen = self._stats_generation
            self._stats_debounce_after_id = self.after(
                120, lambda: self._dispatch_stats_worker(gen)
            )
        else:
            self._dispatch_stats_worker(self._stats_generation)

    def _dispatch_stats_worker(self, generation: int):
        self._stats_debounce_after_id = None
        if getattr(self, "_is_closing", False) or generation != self._stats_generation:
            return
        compute_presets_stats_async(
            app=self,
            presets_snapshot=[dict(p) for p in self.presets],
            excludes_snapshot=self._get_current_global_excludes(),
            generation=generation,
        )
