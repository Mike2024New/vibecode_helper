import customtkinter as ctk

THEME_CHOICES: list[str] = [
    "🌙 Тёмная",
    "☀ Светлая",
    "🌊 Океан",
    "🌲 Изумруд",
    "🔮 Аметист",
]

LABEL_TO_THEME_ID: dict[str, str] = {
    "🌙 Тёмная": "dark",
    "☀ Светлая": "light",
    "🌊 Океан": "ocean",
    "🌲 Изумруд": "emerald",
    "🔮 Аметист": "amethyst",
}

THEME_ID_TO_LABEL: dict[str, str] = {v: k for k, v in LABEL_TO_THEME_ID.items()}

# Кастомные цветовые палитры (поверх базового dark-режима)
CUSTOM_PALETTES: dict[str, dict[str, str]] = {
    "ocean": {
        "root_bg": "#0b1324",
        "tab_bg": "#111c33",
        "scroll_bg": "#0e172a",
        "textbox_bg": "#09101f",
        "textbox_fg": "#e2e8f0",
        "accent_btn": "#0284c7",
        "accent_hover": "#0369a1",
        "tab_selected": "#0284c7",
        "tab_hover": "#0369a1",
        "hint_fg": "#38bdf8",
        "root_lbl_fg": "#38bdf8",
    },
    "emerald": {
        "root_bg": "#0b1915",
        "tab_bg": "#122620",
        "scroll_bg": "#0e201b",
        "textbox_bg": "#081410",
        "textbox_fg": "#e2f1ec",
        "accent_btn": "#059669",
        "accent_hover": "#047857",
        "tab_selected": "#059669",
        "tab_hover": "#047857",
        "hint_fg": "#34d399",
        "root_lbl_fg": "#34d399",
    },
    "amethyst": {
        "root_bg": "#150e21",
        "tab_bg": "#1f1530",
        "scroll_bg": "#191128",
        "textbox_bg": "#100a1a",
        "textbox_fg": "#ede9fe",
        "accent_btn": "#7c3aed",
        "accent_hover": "#6d28d9",
        "tab_selected": "#7c3aed",
        "tab_hover": "#6d28d9",
        "hint_fg": "#c084fc",
        "root_lbl_fg": "#c084fc",
    },
}

_DEFAULT_BLUE_BTNS = {"#1F6AA5", "#1565C0", "#3B8ED0", "#1f6aa5", "#1565c0", "#3b8ed0"}
_ALL_ACCENT_BTNS = _DEFAULT_BLUE_BTNS | {
    p["accent_btn"].lower() for p in CUSTOM_PALETTES.values()
} | {p["accent_btn"].upper() for p in CUSTOM_PALETTES.values()}


def normalize_theme_id(raw_mode: str | None) -> str:
    val = (raw_mode or "dark").strip().lower()
    if val in LABEL_TO_THEME_ID.values():
        return val
    return LABEL_TO_THEME_ID.get((raw_mode or "").strip(), "dark")


def _recolor_buttons_recursive(widget, target_fg: str, target_hover: str):
    for child in widget.winfo_children():
        if isinstance(child, ctk.CTkButton):
            try:
                cur_fg = str(child.cget("fg_color"))
                if cur_fg in _ALL_ACCENT_BTNS:
                    child.configure(fg_color=target_fg, hover_color=target_hover)
            except Exception:
                pass
        _recolor_buttons_recursive(child, target_fg, target_hover)


def apply_app_color_theme(app, theme_id: str):
    """Применяет одну из 5 цветовых тем ко всему окну приложения."""
    clean_id = normalize_theme_id(theme_id)
    app.appearance_mode = clean_id

    if clean_id == "light":
        ctk.set_appearance_mode("light")
        app.configure(fg_color=("gray92", "#1a1a1a"))
        if hasattr(app, "tabview"):
            app.tabview.configure(
                fg_color=("gray86", "#2b2b2b"),
                segmented_button_selected_color="#1F6AA5",
                segmented_button_selected_hover_color="#144870",
            )
        if hasattr(app, "entry_hint_label"):
            app.entry_hint_label.configure(text_color=("#d84315", "#ffb74d"))
        if hasattr(app, "root_label"):
            app.root_label.configure(text_color=("#2e7d32", "#81c784"))
        if hasattr(app, "resource_status_bar"):
            app.resource_status_bar.configure(
                fg_color="#e2e8f0", border_color="#94a3b8"
            )
        if hasattr(app, "resource_status_label"):
            app.resource_status_label.configure(text_color="#0f172a")
        if hasattr(app, "log_box"):
            app.log_box.configure(fg_color=("gray95", "#1d1e1e"), text_color=("gray10", "#dce4ee"))
        if hasattr(app, "notepad_textbox"):
            app.notepad_textbox.configure(fg_color=("gray95", "#1d1e1e"), text_color=("gray10", "#dce4ee"))
        if hasattr(app, "token_textbox"):
            app.token_textbox.configure(fg_color=("gray95", "#1d1e1e"), text_color=("gray10", "#dce4ee"))
        _recolor_buttons_recursive(app, "#1565C0", "#0D47A1")
        return

    ctk.set_appearance_mode("dark")
    palette = CUSTOM_PALETTES.get(clean_id)

    if palette is None:
        # Стандартная тёмная тема
        app.configure(fg_color=("gray92", "#1a1a1a"))
        if hasattr(app, "tabview"):
            app.tabview.configure(
                fg_color=("gray86", "#2b2b2b"),
                segmented_button_selected_color="#1F6AA5",
                segmented_button_selected_hover_color="#144870",
            )
        if hasattr(app, "entry_hint_label"):
            app.entry_hint_label.configure(text_color=("#d84315", "#ffb74d"))
        if hasattr(app, "root_label"):
            app.root_label.configure(text_color=("#2e7d32", "#81c784"))
        if hasattr(app, "resource_status_bar"):
            app.resource_status_bar.configure(
                fg_color="#20262e", border_color="#334155"
            )
        if hasattr(app, "resource_status_label"):
            app.resource_status_label.configure(text_color="#e2e8f0")
        for tb_attr in ("log_box", "notepad_textbox", "token_textbox"):
            tb = getattr(app, tb_attr, None)
            if tb is not None:
                tb.configure(fg_color=("gray95", "#1d1e1e"), text_color=("gray10", "#dce4ee"))
        for scr_attr in ("history_scroll", "presets_scroll", "prompts_scroll"):
            scr = getattr(app, scr_attr, None)
            if scr is not None:
                scr.configure(fg_color=("gray88", "#1e1e1e"))
        _recolor_buttons_recursive(app, "#1565C0", "#0D47A1")
        return

    # Кастомная цветная тёмная тема (Океан / Изумруд / Аметист)
    app.configure(fg_color=palette["root_bg"])
    if hasattr(app, "tabview"):
        app.tabview.configure(
            fg_color=palette["tab_bg"],
            segmented_button_selected_color=palette["tab_selected"],
            segmented_button_selected_hover_color=palette["tab_hover"],
        )
    if hasattr(app, "entry_hint_label"):
        app.entry_hint_label.configure(text_color=palette["hint_fg"])
    if hasattr(app, "root_label"):
        app.root_label.configure(text_color=palette["root_lbl_fg"])
    if hasattr(app, "resource_status_bar"):
        app.resource_status_bar.configure(
            fg_color=palette["textbox_bg"], border_color=palette["accent_btn"]
        )
    if hasattr(app, "resource_status_label"):
        app.resource_status_label.configure(text_color=palette["textbox_fg"])

    for tb_attr in ("log_box", "notepad_textbox", "token_textbox"):
        tb = getattr(app, tb_attr, None)
        if tb is not None:
            tb.configure(fg_color=palette["textbox_bg"], text_color=palette["textbox_fg"])

    for scr_attr in ("history_scroll", "presets_scroll", "prompts_scroll"):
        scr = getattr(app, scr_attr, None)
        if scr is not None:
            scr.configure(fg_color=palette["scroll_bg"])

    _recolor_buttons_recursive(app, palette["accent_btn"], palette["accent_hover"])
