import ctypes
import math
import sys
from .cursor_toast import show_duplicate_confirm_toast
from .main_actions import (
    buffer_contains_any_marker,
    compute_clipboard_hash,
    execute_paste_code,
)
from .ui_theme import apply_toggle_button_style


def _get_clipboard_sequence_number() -> int | None:
    """Возвращает системный счётчик изменений буфера обмена Windows (меняется при каждом Ctrl+C)."""
    if sys.platform == "win32":
        try:
            return int(ctypes.windll.user32.GetClipboardSequenceNumber())
        except Exception:
            return None
    return None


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
            self._last_clipboard_seq = _get_clipboard_sequence_number()
            try:
                current_clip = self.clipboard_get().replace("\r\n", "\n")
                self._last_clipboard_hash = compute_clipboard_hash(current_clip)
            except Exception:
                self._last_clipboard_hash = None

            self.log("[INFO] Авто-ловушка буфера включена (ожидание кода с маркером).")
            self._schedule_auto_watch_poll()
        else:
            if self._auto_watch_after_id is not None:
                self.after_cancel(self._auto_watch_after_id)
                self._auto_watch_after_id = None

            self.log("[INFO] Авто-ловушка буфера выключена.")

        apply_toggle_button_style(
            self, ("auto_watch_btn", "mini_auto_watch_btn"), self.is_auto_watch, "auto_watch"
        )

    def _schedule_auto_watch_poll(self):
        if not self.is_auto_watch:
            return
        self._auto_watch_after_id = self.after(400, self._poll_clipboard_for_marker)

    def _poll_clipboard_for_marker(self):
        if not self.is_auto_watch:
            return

        cur_seq = _get_clipboard_sequence_number()
        last_seq = getattr(self, "_last_clipboard_seq", None)
        seq_changed = cur_seq is not None and cur_seq != last_seq
        if cur_seq is not None:
            self._last_clipboard_seq = cur_seq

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
            elif seq_changed and buffer_contains_any_marker(self, normalized):
                self.log("[INFO] Обнаружено повторное копирование того же блока — запрос подтверждения.")
                show_duplicate_confirm_toast(
                    self,
                    on_confirm=lambda: execute_paste_code(
                        self, silent_if_no_marker=True, force_repeat=True
                    ),
                    is_batch=bool(getattr(self, "is_batch_mode", False)),
                )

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
