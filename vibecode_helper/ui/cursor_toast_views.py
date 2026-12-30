import customtkinter as ctk

TOAST_STYLES: dict[str, tuple[str, str, str]] = {
    "success": ("#1b5e20", "#66bb6a", "✔"),
    "warning": ("#e65100", "#ffb74d", "⚠"),
    "error": ("#8e1b1b", "#ef5350", "✖"),
}


def place_toast_above_cursor(
    app, tw: ctk.CTkToplevel, px: int, py: int, screen_w: int, screen_h: int
):
    """Размещает тост выше курсора (чтобы не перекрывать кнопки чата) с плавным всплытием вверх."""
    tw.update_idletasks()
    w = tw.winfo_reqwidth()
    h = tw.winfo_reqheight()

    pos_x = px + 14
    if pos_x + w > screen_w - 12:
        pos_x = max(12, px - w - 14)

    pos_y = py - h - 18
    if pos_y < 12:
        pos_y = min(screen_h - h - 48, py + 22)

    start_y = pos_y + 10
    tw.wm_geometry(f"+{pos_x}+{start_y}")

    steps = 5
    for step in range(1, steps + 1):
        cur_y = int(round(start_y - (10 * (step / steps))))
        app.after(
            step * 18,
            lambda y=cur_y: tw.wm_geometry(f"+{pos_x}+{y}") if tw.winfo_exists() else None,
        )


def build_status_toast_window(
    app,
    message: str,
    level: str,
    error_report: str,
    on_close,
    on_activate_app,
    on_hover_enter,
    on_hover_leave,
) -> ctk.CTkToplevel:
    bg_color, border_color, icon = TOAST_STYLES.get(level, TOAST_STYLES["success"])

    tw = ctk.CTkToplevel(app)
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
        command=on_close,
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
                app.clipboard_clear()
                app.clipboard_append(error_report)
                app.update()
                if hasattr(app, "log"):
                    app.log("[INFO] Отчёт об ошибках скопирован из уведомления у курсора.")
            except Exception:
                pass
            if btn.winfo_exists():
                btn.configure(text="✔ Готово", fg_color="#2e7d32")
            app.after(450, on_close)

        copy_err_btn.configure(command=_copy_error_and_close)
        copy_err_btn.pack(side="right", padx=(0, 4), pady=6)
        hoverables.append(copy_err_btn)

    for clickable in (card, body_btn):
        clickable.bind("<Button-1>", on_activate_app)
    for hoverable in hoverables:
        hoverable.bind("<Enter>", on_hover_enter, add="+")
        hoverable.bind("<Leave>", on_hover_leave, add="+")

    return tw


def build_confirm_toast_window(
    app,
    message: str,
    on_confirm,
    on_close,
    on_hover_enter,
    on_hover_leave,
) -> ctk.CTkToplevel:
    tw = ctk.CTkToplevel(app)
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
        on_close()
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
        command=on_close,
    )
    no_btn.pack(side="left")

    for hoverable in (tw, card, body_lbl, btns_box, yes_btn, no_btn):
        hoverable.bind("<Enter>", on_hover_enter, add="+")
        hoverable.bind("<Leave>", on_hover_leave, add="+")

    return tw
