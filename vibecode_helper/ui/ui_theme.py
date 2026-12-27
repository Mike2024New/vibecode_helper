NEUTRAL_ICON_BTN_STYLE: dict = {
    "fg_color": ("gray78", "#3a3a3a"),
    "hover_color": ("gray68", "#4a4a4a"),
    "text_color": ("gray10", "white"),
}

ACTIVE_TOGGLE_STYLES: dict[str, dict] = {
    "pin": {
        "fg_color": "#2e7d32",
        "hover_color": "#1b5e20",
        "text_color": "white",
    },
    "auto_watch": {
        "fg_color": "#e65100",
        "hover_color": "#bf360c",
        "text_color": "white",
    },
    "batch": {
        "fg_color": "#6a1b9a",
        "hover_color": "#4a148c",
        "text_color": "white",
    },
}


def apply_toggle_button_style(app, attr_names: tuple[str, ...], is_active: bool, mode: str):
    """Синхронно обновляет визуальное состояние парных toggle-кнопок (полное окно и мини-бар)."""
    style = ACTIVE_TOGGLE_STYLES[mode] if is_active else NEUTRAL_ICON_BTN_STYLE
    for attr in attr_names:
        btn = getattr(app, attr, None)
        if btn is not None and btn.winfo_exists():
            btn.configure(**style)
