import ctypes
import sys
import customtkinter as ctk

from .cursor_toast_views import (
    build_confirm_toast_window,
    build_status_toast_window,
    place_toast_above_cursor,
)


def bring_app_window_to_front(app):
    """Разворачивает окно приложения (даже если оно свёрнуто) и выводит на передний план."""
    try:
        if app.state() == "iconic":
            app.deiconify()
        app.lift()
        app.attributes("-topmost", True)
        app.focus_force()

        if sys.platform == "win32":
            try:
                hwnd = app.winfo_id()
                ctypes.windll.user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                ctypes.windll.user32.SetForegroundWindow(hwnd)
            except Exception:
                pass

        if not getattr(app, "is_pinned", False):
            app.after(150, lambda: app.attributes("-topmost", False) if app.winfo_exists() else None)
    except Exception:
        pass


class CursorToastNotification:
    """Компактное всплывающее уведомление возле курсора мыши о результате вставки."""

    def __init__(self, app):
        self.app = app
        self._win: ctk.CTkToplevel | None = None
        self._close_after_id = None
        self._duration_ms = 4200

    def close(self):
        if self._close_after_id is not None:
            try:
                self.app.after_cancel(self._close_after_id)
            except Exception:
                pass
            self._close_after_id = None

        if self._win is not None:
            try:
                if self._win.winfo_exists():
                    self._win.destroy()
            except Exception:
                pass
            self._win = None

    def _pause_auto_close(self, _event=None):
        if self._close_after_id is not None:
            try:
                self.app.after_cancel(self._close_after_id)
            except Exception:
                pass
            self._close_after_id = None

    def _schedule_auto_close(self, delay_ms: int):
        self._pause_auto_close()
        self._close_after_id = self.app.after(delay_ms, self.close)

    def show(
        self,
        message: str,
        level: str = "success",
        duration_ms: int = 4200,
        error_report: str = "",
    ):
        if getattr(self.app, "_is_closing", False):
            return
        if not getattr(self.app, "cursor_toast_enabled", True):
            return

        self.close()
        self._duration_ms = duration_ms

        try:
            px, py = self.app.winfo_pointerxy()
            screen_w = self.app.winfo_screenwidth()
            screen_h = self.app.winfo_screenheight()
        except Exception:
            return

        def on_toast_click(_event=None):
            self.close()
            bring_app_window_to_front(self.app)

        tw = build_status_toast_window(
            app=self.app,
            message=message,
            level=level,
            error_report=error_report,
            on_close=self.close,
            on_activate_app=on_toast_click,
            on_hover_enter=self._pause_auto_close,
            on_hover_leave=lambda _e=None: self._schedule_auto_close(1800),
        )
        place_toast_above_cursor(self.app, tw, px, py, screen_w, screen_h)
        tw.lift()
        self._win = tw
        self._schedule_auto_close(self._duration_ms)

    def show_confirm(self, message: str, on_confirm, duration_ms: int = 8000):
        """Показывает интерактивный тост у курсора с кнопками «Да» и «Нет»."""
        if getattr(self.app, "_is_closing", False):
            return

        self.close()
        self._duration_ms = duration_ms

        try:
            px, py = self.app.winfo_pointerxy()
            screen_w = self.app.winfo_screenwidth()
            screen_h = self.app.winfo_screenheight()
        except Exception:
            return

        tw = build_confirm_toast_window(
            app=self.app,
            message=message,
            on_confirm=on_confirm,
            on_close=self.close,
            on_hover_enter=self._pause_auto_close,
            on_hover_leave=lambda _e=None: self._schedule_auto_close(3000),
        )
        place_toast_above_cursor(self.app, tw, px, py, screen_w, screen_h)
        tw.lift()
        self._win = tw
        self._schedule_auto_close(self._duration_ms)


def _get_or_create_toast_manager(app) -> CursorToastNotification:
    manager = getattr(app, "_cursor_toast_manager", None)
    if manager is None:
        manager = CursorToastNotification(app)
        app._cursor_toast_manager = manager
    return manager


def show_cursor_toast(
    app,
    message: str,
    level: str = "success",
    duration_ms: int | None = None,
    error_report: str = "",
):
    """Удобная обёртка для показа всплывающего уведомления возле курсора."""
    if not getattr(app, "cursor_toast_enabled", True):
        return
    if duration_ms is None:
        sec = max(1.0, min(15.0, float(getattr(app, "cursor_toast_seconds", 4.0))))
        duration_ms = int(round(sec * 1000))
    _get_or_create_toast_manager(app).show(
        message=message,
        level=level,
        duration_ms=duration_ms,
        error_report=error_report,
    )


def show_duplicate_confirm_toast(app, on_confirm, is_batch: bool = False):
    """Спрашивает пользователя у курсора, нужно ли повторно применить уже скопированный блок."""
    label = (
        "Этот пакет уже применён ранее.\nПрименить ещё раз?"
        if is_batch
        else "Этот блок уже применён ранее.\nПрименить ещё раз?"
    )
    _get_or_create_toast_manager(app).show_confirm(
        message=label,
        on_confirm=on_confirm,
        duration_ms=8000,
    )
