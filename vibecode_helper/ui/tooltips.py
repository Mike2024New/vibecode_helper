from typing import Callable
import customtkinter as ctk

try:
    from CTkToolTip import CTkToolTip as _ExternalCTkToolTip
except Exception:
    _ExternalCTkToolTip = None


def _keep_tooltip_on_top_and_in_bounds(tip_window, widget):
    """Поднимает окно подсказки поверх главного окна (даже при 📌) и не даёт уйти за край экрана."""
    try:
        if tip_window is None or not tip_window.winfo_exists():
            return
        tip_window.attributes("-topmost", True)
        tip_window.lift()

        tip_window.update_idletasks()
        tw_w = tip_window.winfo_reqwidth()
        screen_w = tip_window.winfo_screenwidth()

        cur_x = tip_window.winfo_x()
        cur_y = tip_window.winfo_y()

        # Если подсказка вылезает за правую границу экрана — сдвигаем влево
        if cur_x + tw_w > screen_w - 12:
            new_x = max(12, screen_w - tw_w - 12)
            tip_window.wm_geometry(f"+{new_x}+{cur_y}")
    except Exception:
        pass


class _FallbackTooltip:
    """Резервный лёгкий тултип на случай отсутствия внешнего пакета CTkToolTip."""

    def __init__(self, widget, message: str = "", delay: float = 0.45):
        self.widget = widget
        self.message = message
        self.delay_ms = int(delay * 1000)
        self._after_id = None
        self._tip_window = None

        widget.bind("<Enter>", self._on_enter, add="+")
        widget.bind("<Leave>", self._on_leave, add="+")
        widget.bind("<ButtonPress>", self._on_leave, add="+")

    def configure(self, message: str | None = None, **_kwargs):
        if message is not None:
            self.message = message

    def _on_enter(self, _event=None):
        self._cancel_timer()
        self._after_id = self.widget.after(self.delay_ms, self._show)

    def _on_leave(self, _event=None):
        self._cancel_timer()
        self._hide()

    def _cancel_timer(self):
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _show(self):
        if self._tip_window is not None or not self.message:
            return
        try:
            if not self.widget.winfo_exists():
                return
            x = self.widget.winfo_rootx() + 8
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        except Exception:
            return

        tw = ctk.CTkToplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.attributes("-topmost", True)
        tw.wm_geometry(f"+{x}+{y}")

        lbl = ctk.CTkLabel(
            tw,
            text=self.message,
            font=("Arial", 11),
            fg_color=("#2b2b2b", "#181c22"),
            text_color="white",
            corner_radius=6,
            padx=8,
            pady=4,
        )
        lbl.pack()
        self._tip_window = tw
        _keep_tooltip_on_top_and_in_bounds(tw, self.widget)

    def _hide(self):
        if self._tip_window is not None:
            try:
                self._tip_window.destroy()
            except Exception:
                pass
            self._tip_window = None


def attach_tooltip(widget, text_or_provider: str | Callable[[], str], delay: float = 0.45):
    """
    Привязывает всплывающую подсказку к виджету CustomTkinter.
    Гарантирует отображение поверх окна в режиме 📌 и обновляет текст динамически.
    """
    initial_text = (
        text_or_provider() if callable(text_or_provider) else str(text_or_provider)
    )

    if _ExternalCTkToolTip is not None:
        tip = _ExternalCTkToolTip(
            widget,
            message=initial_text,
            delay=delay,
            follow=False,
            x_offset=8,
            y_offset=18,
            alpha=0.95,
            corner_radius=6,
            padding=(8, 4),
            font=("Arial", 11),
        )
        # Поднимаем окно CTkToolTip поверх главного окна при каждом появлении
        tip.bind("<Map>", lambda _e: _keep_tooltip_on_top_and_in_bounds(tip, widget), add="+")
    else:
        tip = _FallbackTooltip(widget, message=initial_text, delay=delay)

    def _on_widget_enter(_event=None):
        if callable(text_or_provider):
            try:
                tip.configure(message=text_or_provider())
            except Exception:
                pass
        if _ExternalCTkToolTip is not None:
            delay_ms = int(delay * 1000) + 25
            widget.after(delay_ms, lambda: _keep_tooltip_on_top_and_in_bounds(tip, widget))

    widget.bind("<Enter>", _on_widget_enter, add="+")
    return tip


def format_hotkey_hint(app, action_key: str, default_combo: str) -> str:
    """Возвращает строку вида ' [Ctrl+M]' или '' если комбинация отключена."""
    hk_map = getattr(app, "hotkeys", {})
    combo = hk_map.get(action_key, default_combo)
    if not combo or combo == "Отключено":
        return ""
    return f" [{combo}]"
