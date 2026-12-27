import customtkinter as ctk

AVAILABLE_HOTKEYS: dict[str, tuple[str, int, str]] = {
    "Ctrl+Space": ("ctrl", 32, "space"),
    "Ctrl+Shift+Space": ("ctrl+shift", 32, "space"),
    "Ctrl+M": ("ctrl", 77, "m"),
    "Ctrl+B": ("ctrl", 66, "b"),
    "Ctrl+E": ("ctrl", 69, "e"),
    "Ctrl+T": ("ctrl", 84, "t"),
    "Ctrl+R": ("ctrl", 82, "r"),
    "Ctrl+D": ("ctrl", 68, "d"),
    "Ctrl+Q": ("ctrl", 81, "q"),
    "Alt+Space": ("alt", 32, "space"),
    "F2": ("none", 113, "f2"),
    "F4": ("none", 115, "f4"),
    "F8": ("none", 119, "f8"),
    "F9": ("none", 120, "f9"),
    "Отключено": ("disabled", 0, ""),
}

DEFAULT_HOTKEYS: dict[str, str] = {
    "stt_ptt": "Ctrl+Space",
    "toggle_compact": "Ctrl+M",
    "toggle_batch": "Ctrl+B",
    "toggle_auto_watch": "Ctrl+E",
    "toggle_pin": "Ctrl+T",
}

HOTKEY_ACTIONS_SPEC: list[tuple[str, str, str]] = [
    (
        "stt_ptt",
        "🎙 Диктовка (Push-to-Talk)",
        "Зажмите в поле блокнота и говорите, отпустите — текст вставится",
    ),
    (
        "toggle_compact",
        "🗕 Компактный мини-режим",
        "Быстро сворачивает окно в мини-панель и разворачивает обратно",
    ),
    (
        "toggle_batch",
        "📦 Пакетный режим мульти-вставки",
        "Переключает пакетный разбор нескольких файлов из буфера",
    ),
    (
        "toggle_auto_watch",
        "⚡ Авто-ловушка буфера обмена",
        "Включает и выключает автоматический перехват кода с тегами",
    ),
    (
        "toggle_pin",
        "📌 Поверх всех окон",
        "Закрепляет окно поверх остальных окон и снимает закрепление",
    ),
]


class HotkeysDialog(ctk.CTkToplevel):
    """Модальное окно настройки горячих клавиш приложения."""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent_app = parent
        self.option_menus: dict[str, ctk.CTkOptionMenu] = {}

        self.title("⌨ Настройка горячих клавиш")
        self.geometry("560x470")
        self.minsize(520, 420)

        if getattr(parent, "is_pinned", False):
            self.attributes("-topmost", True)

        self.transient(parent)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self,
            text="Настройка горячих клавиш (свободные от системных сочетаний):",
            font=("Arial", 13, "bold"),
        ).grid(row=0, column=0, padx=18, pady=(12, 6), sticky="w")

        list_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=("gray88", "#1e1e1e"),
            corner_radius=8,
        )
        list_scroll.grid(row=1, column=0, padx=18, pady=(0, 8), sticky="nsew")
        list_scroll.grid_columnconfigure(0, weight=1)

        saved_hotkeys = getattr(parent, "hotkeys", {})
        all_choices = list(AVAILABLE_HOTKEYS.keys())

        for row_idx, (action_key, title, desc) in enumerate(HOTKEY_ACTIONS_SPEC):
            card = ctk.CTkFrame(
                list_scroll,
                fg_color=("gray95", "#2b2b2b"),
                corner_radius=8,
                border_width=1,
                border_color=("gray75", "#3d3d3d"),
            )
            card.grid(row=row_idx, column=0, padx=4, pady=4, sticky="ew")
            card.grid_columnconfigure(0, weight=1)

            info_box = ctk.CTkFrame(card, fg_color="transparent")
            info_box.grid(row=0, column=0, padx=12, pady=6, sticky="ew")

            ctk.CTkLabel(
                info_box,
                text=title,
                font=("Arial", 12, "bold"),
                anchor="w",
            ).pack(anchor="w")

            ctk.CTkLabel(
                info_box,
                text=desc,
                font=("Arial", 11),
                text_color=("gray35", "gray70"),
                wraplength=310,
                justify="left",
                anchor="w",
            ).pack(anchor="w")

            current_val = saved_hotkeys.get(action_key, DEFAULT_HOTKEYS[action_key])
            if current_val not in AVAILABLE_HOTKEYS:
                current_val = DEFAULT_HOTKEYS[action_key]

            menu = ctk.CTkOptionMenu(
                card,
                values=all_choices,
                width=165,
                height=30,
                font=("Consolas", 12, "bold"),
            )
            menu.set(current_val)
            menu.grid(row=0, column=1, padx=12, pady=8)
            self.option_menus[action_key] = menu

        self.status_label = ctk.CTkLabel(
            self,
            text="ℹ Системные сочетания (Ctrl+C, Ctrl+V, Ctrl+A, Enter) зарезервированы.",
            font=("Arial", 11),
            text_color=("gray40", "gray60"),
            anchor="w",
        )
        self.status_label.grid(row=2, column=0, padx=18, pady=(0, 8), sticky="ew")

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=3, column=0, padx=18, pady=(0, 14), sticky="ew")

        ctk.CTkButton(
            btn_row,
            text="Сбросить по умолчанию",
            width=165,
            height=34,
            font=("Arial", 11, "bold"),
            fg_color="#37474F",
            hover_color="#263238",
            command=self.reset_defaults,
        ).pack(side="left")

        ctk.CTkButton(
            btn_row,
            text="Отмена",
            width=90,
            height=34,
            font=("Arial", 12),
            fg_color=("gray75", "#3a3a3a"),
            hover_color=("gray65", "#4a4a4a"),
            text_color=("gray10", "white"),
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_row,
            text="✔ Сохранить",
            width=120,
            height=34,
            font=("Arial", 12, "bold"),
            fg_color="#2e7d32",
            hover_color="#1b5e20",
            command=self.on_save,
        ).pack(side="right")

    def reset_defaults(self):
        for action_key, default_combo in DEFAULT_HOTKEYS.items():
            if action_key in self.option_menus:
                self.option_menus[action_key].set(default_combo)
        self.status_label.configure(
            text="✔ Восстановлены комбинации по умолчанию (нажмите «Сохранить»)",
            text_color=("#2e7d32", "#81c784"),
        )

    def on_save(self):
        new_hotkeys: dict[str, str] = {}
        used_combos: dict[str, str] = {}

        for action_key, title, _ in HOTKEY_ACTIONS_SPEC:
            chosen = self.option_menus[action_key].get()
            if chosen != "Отключено":
                if chosen in used_combos:
                    self.status_label.configure(
                        text=f"⚠ Конфликт: [{chosen}] назначено сразу на «{used_combos[chosen]}» и «{title}»!",
                        text_color=("#c62828", "#ef5350"),
                    )
                    return
                used_combos[chosen] = title
            new_hotkeys[action_key] = chosen

        self.parent_app.hotkeys = new_hotkeys
        self.parent_app.save_presets_config()

        if hasattr(self.parent_app, "refresh_hotkeys_summary"):
            self.parent_app.refresh_hotkeys_summary()

        self.parent_app.log("[НАСТРОЙКИ] Обновлены горячие клавиши действий.")
        self.destroy()
