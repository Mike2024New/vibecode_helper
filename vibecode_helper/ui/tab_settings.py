import customtkinter as ctk


class SettingsTabMixin:
    """Логика и интерфейс вкладки «⚙ Настройки»."""

    def build_settings_tab(self):
        self.tab_settings.grid_columnconfigure(0, weight=1)
        self.tab_settings.grid_rowconfigure(3, weight=1)

        # Карточка 1: Рабочая директория
        root_card = ctk.CTkFrame(
            self.tab_settings, fg_color=("gray88", "#242424"), corner_radius=8
        )
        root_card.grid(row=0, column=0, padx=10, pady=(8, 5), sticky="ew")

        ctk.CTkLabel(
            root_card,
            text="Рабочая директория (только на текущую сессию):",
            font=("Arial", 13, "bold"),
        ).pack(anchor="w", padx=14, pady=(6, 3))

        dir_row = ctk.CTkFrame(root_card, fg_color="transparent")
        dir_row.pack(fill="x", padx=14, pady=(2, 8))

        ctk.CTkButton(
            dir_row,
            text="📁 Выбрать папку",
            width=150,
            height=30,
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

        # Карточка 2: Тема, глубина истории и поиск маркера пути
        mid_card = ctk.CTkFrame(
            self.tab_settings, fg_color=("gray88", "#242424"), corner_radius=8
        )
        mid_card.grid(row=1, column=0, padx=10, pady=5, sticky="ew")

        theme_row = ctk.CTkFrame(mid_card, fg_color="transparent")
        theme_row.pack(fill="x", padx=14, pady=(8, 4))

        ctk.CTkLabel(
            theme_row, text="Тема интерфейса:", font=("Arial", 13, "bold")
        ).pack(side="left", padx=(0, 12))

        self.theme_switch = ctk.CTkSegmentedButton(
            theme_row,
            values=["🌙 Тёмная", "☀ Светлая"],
            width=210,
            height=28,
            font=("Arial", 12),
            command=self.change_theme,
        )
        self.theme_switch.set(
            "☀ Светлая" if self.appearance_mode == "light" else "🌙 Тёмная"
        )
        self.theme_switch.pack(side="left")

        hist_row = ctk.CTkFrame(mid_card, fg_color="transparent")
        hist_row.pack(fill="x", padx=14, pady=(4, 4))

        ctk.CTkLabel(
            hist_row, text="Глубина истории (откат):", font=("Arial", 13, "bold")
        ).pack(side="left", padx=(0, 12))

        self.history_slider = ctk.CTkSlider(
            hist_row,
            from_=3,
            to=50,
            number_of_steps=47,
            width=190,
            command=self.change_history_limit,
        )
        self.history_slider.set(self.history_limit)
        self.history_slider.pack(side="left", padx=(0, 10))

        self.history_limit_label = ctk.CTkLabel(
            hist_row,
            text=f"{self.history_limit} действ.",
            font=("Arial", 13, "bold"),
        )
        self.history_limit_label.pack(side="left")

        marker_row = ctk.CTkFrame(mid_card, fg_color="transparent")
        marker_row.pack(fill="x", padx=14, pady=(4, 8))

        ctk.CTkLabel(
            marker_row,
            text="Поиск маркера пути в коде (первых строк):",
            font=("Arial", 13, "bold"),
        ).pack(side="left", padx=(0, 12))

        self.marker_lines_slider = ctk.CTkSlider(
            marker_row,
            from_=1,
            to=50,
            number_of_steps=49,
            width=160,
            command=self.change_marker_search_lines,
        )
        self.marker_lines_slider.set(self.marker_search_lines)
        self.marker_lines_slider.pack(side="left", padx=(0, 10))

        self.marker_lines_label = ctk.CTkLabel(
            marker_row,
            text=f"{self.marker_search_lines} стр.",
            font=("Arial", 13, "bold"),
        )
        self.marker_lines_label.pack(side="left")

        # Карточка 3: Настройки шрифта
        font_card = ctk.CTkFrame(
            self.tab_settings, fg_color=("gray88", "#242424"), corner_radius=8
        )
        font_card.grid(row=2, column=0, padx=10, pady=5, sticky="ew")

        controls_row = ctk.CTkFrame(font_card, fg_color="transparent")
        controls_row.pack(fill="x", padx=14, pady=8)

        ctk.CTkLabel(
            controls_row, text="Шрифт:", font=("Arial", 13, "bold")
        ).pack(side="left", padx=(0, 8))

        self.font_menu = ctk.CTkOptionMenu(
            controls_row,
            values=["Consolas", "Courier New", "Segoe UI", "Arial"],
            width=135,
            height=28,
            command=self.change_font_family,
        )
        self.font_menu.set(self.font_family)
        self.font_menu.pack(side="left", padx=(0, 18))

        ctk.CTkLabel(
            controls_row, text="Размер:", font=("Arial", 13, "bold")
        ).pack(side="left", padx=(0, 8))

        self.font_slider = ctk.CTkSlider(
            controls_row,
            from_=12,
            to=22,
            number_of_steps=10,
            width=160,
            command=self.change_font_size,
        )
        self.font_slider.set(self.font_size)
        self.font_slider.pack(side="left", padx=(0, 10))

        self.font_size_label = ctk.CTkLabel(
            controls_row, text=f"{self.font_size} px", font=("Arial", 13, "bold")
        )
        self.font_size_label.pack(side="left")

        # Нижний колонтитул с версией приложения
        footer_row = ctk.CTkFrame(self.tab_settings, fg_color="transparent")
        footer_row.grid(row=3, column=0, padx=12, pady=(4, 4), sticky="sew")

        ctk.CTkLabel(
            footer_row,
            text=f"VibeCode Helper v{self.app_version}",
            font=("Consolas", 11, "bold"),
            text_color=("gray45", "gray60"),
        ).pack(side="left", anchor="s")

    def change_theme(self, choice: str):
        self.appearance_mode = "light" if "Светлая" in choice else "dark"
        ctk.set_appearance_mode(self.appearance_mode)
        self.save_presets_config()
        label = "светлая" if self.appearance_mode == "light" else "тёмная"
        self.log(f"[INFO] Включена {label} тема оформления.")

    def change_history_limit(self, value: float):
        self.history_limit = int(round(value))
        self.history_limit_label.configure(text=f"{self.history_limit} действ.")
        self.history_header_label.configure(text=f"История изменений (до {self.history_limit}):")
        self.history.set_limit(self.history_limit)
        self.render_history_list()
        self.save_presets_config()

    def change_marker_search_lines(self, value: float):
        self.marker_search_lines = int(round(value))
        self.marker_lines_label.configure(text=f"{self.marker_search_lines} стр.")
        self.save_presets_config()
