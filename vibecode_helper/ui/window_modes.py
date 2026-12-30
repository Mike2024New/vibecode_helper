import re
from .ui_theme import apply_toggle_button_style


class WindowModesMixin:
    """Управление режимами главного окна: поверх всех окон, мини-режим и пакетный режим."""

    def toggle_pin(self):
        self.is_pinned = not self.is_pinned
        self.attributes("-topmost", self.is_pinned)
        apply_toggle_button_style(self, ("pin_btn", "mini_pin_btn"), self.is_pinned, "pin")

        state_str = "закреплено поверх остальных окон." if self.is_pinned else "откреплено."
        self.log(f"[INFO] Окно {state_str}")

    def toggle_batch_mode(self):
        """Включает или выключает режим пакетной мульти-вставки всех файлов из ответа ИИ."""
        self.is_batch_mode = not self.is_batch_mode
        apply_toggle_button_style(
            self, ("batch_mode_btn", "mini_batch_btn"), self.is_batch_mode, "batch"
        )

        if self.is_batch_mode:
            self.log("[INFO] Включён пакетный режим (мульти-вставка всех тегов из буфера).")
        else:
            self.log("[INFO] Пакетный режим выключен (обычная вставка одного файла).")

    def toggle_compact_mode(self):
        """Переключает между полным интерфейсом и компактной панелью 370x110."""
        self.is_compact_mode = not self.is_compact_mode

        if self.is_compact_mode:
            self._full_geometry_backup = self.geometry()
            match = re.match(r"^\d+x\d+\+(-?\d+)\+(-?\d+)$", self._full_geometry_backup)
            x, y = (int(match.group(1)), int(match.group(2))) if match else (100, 100)

            self.tabview.grid_remove()
            if hasattr(self, "resource_status_bar"):
                self.resource_status_bar.grid_remove()
            self.mini_frame.grid(row=0, column=0, padx=6, pady=6, sticky="nsew")
            self.minsize(370, 110)
            self.geometry(f"370x110+{x}+{y}")
        else:
            mini_geom = self.geometry()
            match = re.match(r"^\d+x\d+\+(-?\d+)\+(-?\d+)$", mini_geom)
            cur_x, cur_y = (int(match.group(1)), int(match.group(2))) if match else (100, 100)

            w, h = 820, 460
            if self._full_geometry_backup:
                full_match = re.match(r"^(\d+)x(\d+)", self._full_geometry_backup)
                if full_match:
                    w = max(720, int(full_match.group(1)))
                    h = max(400, int(full_match.group(2)))

            self.mini_frame.grid_remove()
            self.tabview.grid(row=0, column=0, padx=10, pady=(4, 4), sticky="nsew")
            if hasattr(self, "resource_status_bar"):
                self.resource_status_bar.grid(row=1, column=0, padx=10, pady=(0, 6), sticky="ew")
            self.minsize(720, 400)
            self.geometry(f"{w}x{h}+{cur_x}+{cur_y}")
