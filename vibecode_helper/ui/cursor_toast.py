import ctypes
import sys
import customtkinter as ctk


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

    STYLES: dict[str, tuple[str, str, str]] = {
        "success": ("#1b5e20", "#66bb6a", "✔"),
        "warning": ("#e65100", "#ffb74d", "⚠"),
        "error": ("#8e1b1b", "#ef5350", "✖"),
    }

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

        bg_color, border_color, icon = self.STYLES.get(level, self.STYLES["success"])

        try:
            px, py = self.app.winfo_pointerxy()
            screen_w = self.app.winfo_screenwidth()
            screen_h = self.app.winfo_screenheight()
        except Exception:
            return

        tw = ctk.CTkToplevel(self.app)
        tw.wm_overrideredirect(True)
        tw.attributes("-topmost", True)
        try:
            tw.attributes("-alpha", 0.96)
        except Exception:
            pass

        card = ctk.CTkFrame(
            tw,
            fg_color=bg_color,
            corner_radius=8,
            border_width=2,
            border_color=border_color,
        )
        card.pack(fill="both", expand=True)

        body_btn = ctk.CTkLabel(
            card,
            text=f"{icon}  {message}",
            font=("Consolas", 12, "bold"),
            text_color="white",
            wraplength=340,
            justify="left",
            anchor="w",
            cursor="hand2",
        )
        body_btn.pack(side="left", padx=(12, 8), pady=8)

        close_btn = ctk.CTkButton(
            card,
            text="✕",
            width=22,
            height=22,
            font=("Arial", 11, "bold"),
            fg_color="transparent",
            hover_color="#000000",
            text_color="white",
            command=self.close,
        )
        close_btn.pack(side="right", padx=(0, 8), pady=6)

        hoverables = [tw, card, body_btn, close_btn]

        if error_report:
            copy_err_btn = ctk.CTkButton(
                card,
                text="📋 Ошибка",
                width=82,
                height=24,
                font=("Arial", 11, "bold"),
                fg_color="#212121",
                hover_color="#000000",
                border_width=1,
                border_color="white",
                text_color="white",
            )

            def _copy_error_and_close(btn=copy_err_btn):
                try:
                    self.app.clipboard_clear()
                    self.app.clipboard_append(error_report)
                    self.app.update()
                    if hasattr(self.app, "log"):
                        self.app.log("[INFO] Отчёт об ошибках скопирован из уведомления у курсора.")
                except Exception:
                    pass
                if btn.winfo_exists():
                    btn.configure(text="✔ Готово", fg_color="#2e7d32")
                self.app.after(450, self.close)

            copy_err_btn.configure(command=_copy_error_and_close)
            copy_err_btn.pack(side="right", padx=(0, 4), pady=6)
            hoverables.append(copy_err_btn)

        def on_toast_click(_event=None):
            self.close()
            bring_app_window_to_front(self.app)

        def on_mouse_enter(_event=None):
            if self._close_after_id is not None:
                try:
                    self.app.after_cancel(self._close_after_id)
                except Exception:
                    pass
                self._close_after_id = None

        def on_mouse_leave(_event=None):
            self._schedule_auto_close(1800)

        for clickable in (card, body_btn):
            clickable.bind("<Button-1>", on_toast_click)
        for hoverable in hoverables:
            hoverable.bind("<Enter>", on_mouse_enter, add="+")
            hoverable.bind("<Leave>", on_mouse_leave, add="+")

        tw.update_idletasks()
        w = tw.winfo_reqwidth()
        h = tw.winfo_reqheight()

        pos_x = px + 16
        pos_y = py + 18
        if pos_x + w > screen_w - 12:
            pos_x = max(12, px - w - 14)
        if pos_y + h > screen_h - 48:
            pos_y = max(12, py - h - 14)

        tw.wm_geometry(f"+{pos_x}+{pos_y}")
        tw.lift()
        self._win = tw
        self._schedule_auto_close(self._duration_ms)

    def _schedule_auto_close(self, delay_ms: int):
        if self._close_after_id is not None:
            try:
                self.app.after_cancel(self._close_after_id)
            except Exception:
                pass
        self._close_after_id = self.app.after(delay_ms, self.close)


    def show_confirm(
        self,
        message: str,
        on_confirm,
        duration_ms: int = 8000,
    ):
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

        tw = ctk.CTkToplevel(self.app)
        tw.wm_overrideredirect(True)
        tw.attributes("-topmost", True)
        try:
            tw.attributes("-alpha", 0.97)
        except Exception:
            pass

        card = ctk.CTkFrame(
            tw,
            fg_color="#263238",
            corner_radius=8,
            border_width=2,
            border_color="#ffb74d",
        )
        card.pack(fill="both", expand=True)

        body_lbl = ctk.CTkLabel(
            card,
            text=f"🔁  {message}",
            font=("Consolas", 12, "bold"),
            text_color="white",
            wraplength=290,
            justify="left",
            anchor="w",
        )
        body_lbl.pack(side="left", padx=(12, 8), pady=8)

        btns_box = ctk.CTkFrame(card, fg_color="transparent")
        btns_box.pack(side="right", padx=(0, 8), pady=6)

        def _on_yes():
            self.close()
            on_confirm()

        yes_btn = ctk.CTkButton(
            btns_box,
            text="✔ Да",
            width=54,
            height=24,
            font=("Arial", 11, "bold"),
            fg_color="#2e7d32",
            hover_color="#1b5e20",
            text_color="white",
            command=_on_yes,
        )
        yes_btn.pack(side="left", padx=(0, 4))

        no_btn = ctk.CTkButton(
            btns_box,
            text="Нет",
            width=46,
            height=24,
            font=("Arial", 11, "bold"),
            fg_color="#546e7a",
            hover_color="#37474f",
            text_color="white",
            command=self.close,
        )
        no_btn.pack(side="left")

        def on_mouse_enter(_event=None):
            if self._close_after_id is not None:
                try:
                    self.app.after_cancel(self._close_after_id)
                except Exception:
                    pass
                self._close_after_id = None

        def on_mouse_leave(_event=None):
            self._schedule_auto_close(3000)

        for hoverable in (tw, card, body_lbl, btns_box, yes_btn, no_btn):
            hoverable.bind("<Enter>", on_mouse_enter, add="+")
            hoverable.bind("<Leave>", on_mouse_leave, add="+")

        tw.update_idletasks()
        w = tw.winfo_reqwidth()
        h = tw.winfo_reqheight()

        pos_x = px + 16
        pos_y = py + 18
        if pos_x + w > screen_w - 12:
            pos_x = max(12, px - w - 14)
        if pos_y + h > screen_h - 48:
            pos_y = max(12, py - h - 14)

        tw.wm_geometry(f"+{pos_x}+{pos_y}")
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
