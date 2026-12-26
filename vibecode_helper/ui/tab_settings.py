import customtkinter as ctk


class SettingsTabMixin:
    """Логика и интерфейс вкладки «⚙ Настройки»."""

    def build_settings_tab(self):
        self.tab_settings.grid_columnconfigure(0, weight=1)

        root_card = ctk.CTkFrame(
            self.tab_settings, fg_color=("gray88", "#242424"), corner_radius=8
        )
        root_card.grid(row=0, column=0, padx=10, pady=(10, 6), sticky="ew")

        ctk.CTkLabel(
            root_card,
            text="Рабочая директория (только на текущую сессию):",
            font=("Arial", 13, "bold"),
        ).pack(anchor="w", padx=14, pady=(8, 4))

        dir_row = ctk.CTkFrame(root_card, fg_color="transparent")
        dir_row.pack(fill="x", padx=14, pady=(2, 10))

        ctk.CTkButton(
            dir_row,
            text="📁 Выбрать папку",
            width=150,
            height=32,
            font=("Arial", 13),
            command=self.select_project_root,
        ).pack(side="left")

        self.settings_root_label = ctk.CTkLabel(
            dir_row,
            text=self.project_root,
            text_color=("gray30", "gray75"),
            font=("Consolas", 12),
        )
        self.settings_root_label.pack(side="left", padx=12)

        theme_card = ctk.CTkFrame(
            self.tab_settings, fg_color=("gray88", "#242424"), corner_radius=8
        )
        theme_card.grid(row=1, column=0, padx=10, pady=6, sticky="ew")

        theme_row = ctk.CTkFrame(theme_card, fg_color="transparent")
        theme_row.pack(fill="x", padx=14, pady=10)

        ctk.CTkLabel(
            theme_row, text="Тема интерфейса:", font=("Arial", 13, "bold")
        ).pack(side="left", padx=(0, 14))

        self.theme_switch = ctk.CTkSegmentedButton(
            theme_row,
            values=["🌙 Тёмная", "☀ Светлая"],
            width=220,
            height=30,
            font=("Arial", 13),
            command=self.change_theme,
        )
        self.theme_switch.set(
            "☀ Светлая" if self.appearance_mode == "light" else "🌙 Тёмная"
        )
        self.theme_switch.pack(side="left")

        font_card = ctk.CTkFrame(
            self.tab_settings, fg_color=("gray88", "#242424"), corner_radius=8
        )
        font_card.grid(row=2, column=0, padx=10, pady=6, sticky="ew")

        ctk.CTkLabel(
            font_card,
            text="Внешний вид текста:",
            font=("Arial", 13, "bold"),
        ).pack(anchor="w", padx=14, pady=(8, 4))

        controls_row = ctk.CTkFrame(font_card, fg_color="transparent")
        controls_row.pack(fill="x", padx=14, pady=(2, 12))

        ctk.CTkLabel(
            controls_row, text="Стиль шрифта:", font=("Arial", 13)
        ).pack(side="left", padx=(0, 8))

        self.font_menu = ctk.CTkOptionMenu(
            controls_row,
            values=["Consolas", "Courier New", "Segoe UI", "Arial"],
            width=140,
            height=30,
            command=self.change_font_family,
        )
        self.font_menu.set(self.font_family)
        self.font_menu.pack(side="left", padx=(0, 20))

        ctk.CTkLabel(
            controls_row, text="Размер:", font=("Arial", 13)
        ).pack(side="left", padx=(0, 8))

        self.font_slider = ctk.CTkSlider(
            controls_row,
            from_=12,
            to=22,
            number_of_steps=10,
            width=170,
            command=self.change_font_size,
        )
        self.font_slider.set(self.font_size)
        self.font_slider.pack(side="left", padx=(0, 10))

        self.font_size_label = ctk.CTkLabel(
            controls_row, text=f"{self.font_size} px", font=("Arial", 13, "bold")
        )
        self.font_size_label.pack(side="left")

    def change_theme(self, choice: str):
        self.appearance_mode = "light" if "Светлая" in choice else "dark"
        ctk.set_appearance_mode(self.appearance_mode)
        self.save_presets_config()
        label = "светлая" if self.appearance_mode == "light" else "тёмная"
        self.log(f"[INFO] Включена {label} тема оформления.")
