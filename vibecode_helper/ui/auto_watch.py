import math
from .main_actions import compute_clipboard_hash, execute_paste_code


def _interpolate_hex_color(hex_a: str, hex_b: str, t: float) -> str:
    """Плавно смешивает два HEX-цвета (t от 0.0 до 1.0)."""
    t = max(0.0, min(1.0, t))
    ra, ga, ba = int(hex_a[1:3], 16), int(hex_a[3:5], 16), int(hex_a[5:7], 16)
    rb, gb, bb = int(hex_b[1:3], 16), int(hex_b[3:5], 16), int(hex_b[5:7], 16)
    r = int(round(ra + (rb - ra) * t))
    g = int(round(ga + (gb - ga) * t))
    b = int(round(ba + (bb - ba) * t))
    return f"#{r:02x}{g:02x}{b:02x}"


class AutoWatchMixin:
    """Авто-ловушка буфера обмена и плавная анимация подтверждения вставки."""

    def toggle_auto_watch(self):
        """Включает или выключает автоматический перехват кода с маркером из буфера обмена."""
        self.is_auto_watch = not self.is_auto_watch

        if self.is_auto_watch:
            try:
                current_clip = self.clipboard_get().replace("\r\n", "\n")
                self._last_clipboard_hash = compute_clipboard_hash(current_clip)
            except Exception:
                self._last_clipboard_hash = None

            btn_kwargs = {
                "fg_color": "#e65100",
                "hover_color": "#bf360c",
                "text_color": "white",
            }
            self.log("[INFO] Авто-ловушка буфера включена (ожидание кода с маркером).")
            self._schedule_auto_watch_poll()
        else:
            if self._auto_watch_after_id is not None:
                self.after_cancel(self._auto_watch_after_id)
                self._auto_watch_after_id = None

            btn_kwargs = {
                "fg_color": ("gray78", "#3a3a3a"),
                "hover_color": ("gray68", "#4a4a4a"),
                "text_color": ("gray10", "white"),
            }
            self.log("[INFO] Авто-ловушка буфера выключена.")

        if hasattr(self, "auto_watch_btn"):
            self.auto_watch_btn.configure(**btn_kwargs)
        if hasattr(self, "mini_auto_watch_btn"):
            self.mini_auto_watch_btn.configure(**btn_kwargs)

    def _schedule_auto_watch_poll(self):
        if not self.is_auto_watch:
            return
        self._auto_watch_after_id = self.after(400, self._poll_clipboard_for_marker)

    def _poll_clipboard_for_marker(self):
        if not self.is_auto_watch:
            return

        try:
            clip = self.clipboard_get()
        except Exception:
            clip = ""

        if clip and clip.strip():
            normalized = clip.replace("\r\n", "\n")
            clip_hash = compute_clipboard_hash(normalized)
            if clip_hash != self._last_clipboard_hash:
                self._last_clipboard_hash = clip_hash
                execute_paste_code(self, silent_if_no_marker=True)

        self._schedule_auto_watch_poll()

    def pulse_paste_buttons(self):
        """Плавно переливает цвет кнопок «Вставить» (синий -> мягкий зелёный -> синий)."""
        if self._pulse_after_id is not None:
            self.after_cancel(self._pulse_after_id)
            self._pulse_after_id = None

        base_hex = "#1F6AA5"
        glow_hex = "#2E7D32"
        total_steps = 28
        step_delay_ms = 42

        def animate(step: int):
            if step > total_steps:
                for btn_name in ("main_paste_btn", "mini_paste_btn"):
                    btn = getattr(self, btn_name, None)
                    if btn is not None and btn.winfo_exists():
                        btn.configure(fg_color=base_hex)
                self._pulse_after_id = None
                return

            progress = math.sin(math.pi * (step / total_steps))
            current_color = _interpolate_hex_color(base_hex, glow_hex, progress)

            for btn_name in ("main_paste_btn", "mini_paste_btn"):
                btn = getattr(self, btn_name, None)
                if btn is not None and btn.winfo_exists():
                    btn.configure(fg_color=current_color)

            self._pulse_after_id = self.after(step_delay_ms, lambda: animate(step + 1))

        animate(0)
