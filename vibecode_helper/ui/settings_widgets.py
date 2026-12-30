import customtkinter as ctk
from .settings_cards import (
    build_behavior_card,
    build_corrupt_markers_card,
    build_font_card,
    build_hotkeys_card,
    build_root_dir_card,
    build_tag_prefix_card,
)


def build_settings_tab_layout(app):
    """Создаёт все UI-элементы вкладки «⚙ Настройки»."""
    app.tab_settings.grid_columnconfigure(0, weight=1)
    app.tab_settings.grid_rowconfigure(0, weight=1)

    scroll = ctk.CTkScrollableFrame(
        app.tab_settings,
        fg_color=("gray86", "#2b2b2b"),
        bg_color=("gray86", "#2b2b2b"),
    )
    scroll.grid(row=0, column=0, padx=4, pady=2, sticky="nsew")
    scroll.grid_columnconfigure(0, weight=1)

    build_root_dir_card(scroll, app, row=0)
    build_hotkeys_card(scroll, app, row=1)
    build_behavior_card(scroll, app, row=2)
    build_font_card(scroll, app, row=3)
    build_corrupt_markers_card(scroll, app, row=4)
    build_tag_prefix_card(scroll, app, row=5)

    footer_row = ctk.CTkFrame(scroll, fg_color="transparent")
    footer_row.grid(row=6, column=0, padx=8, pady=(6, 4), sticky="ew")

    ctk.CTkLabel(
        footer_row,
        text=f"VibeCode Helper v{app.app_version}",
        font=("Consolas", 11, "bold"),
        text_color=("gray45", "gray60"),
    ).pack(side="left")
