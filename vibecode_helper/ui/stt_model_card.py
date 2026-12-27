import webbrowser
from typing import Callable
import customtkinter as ctk

from ..stt_downloader import ModelInstallState
from .tooltips import attach_tooltip


def create_builtin_stt_card(
    parent,
    row_idx: int,
    state: ModelInstallState,
    selected_var: ctk.StringVar,
    is_downloading: bool,
    on_start_download: Callable[[ModelInstallState, bool], None],
):
    """Создаёт карточку встроенной модели GigaAM с радиокнопкой, ссылкой на HF, лицензией и кнопками."""
    spec = state.spec
    card = ctk.CTkFrame(
        parent,
        fg_color=("gray95", "#2b2b2b"),
        corner_radius=8,
        border_width=1,
        border_color=("#64b5f6", "#2c4c6e") if state.is_installed else ("gray75", "#3d3d3d"),
    )
    card.grid(row=row_idx, column=0, padx=4, pady=4, sticky="ew")
    card.grid_columnconfigure(1, weight=1)

    rb = ctk.CTkRadioButton(
        card,
        text="",
        width=24,
        variable=selected_var,
        value=spec.folder_name,
        state="normal" if state.is_installed else "disabled",
    )
    rb.grid(row=0, column=0, padx=(10, 4), pady=8)

    info_box = ctk.CTkFrame(card, fg_color="transparent")
    info_box.grid(row=0, column=1, padx=(2, 8), pady=6, sticky="ew")

    title_row = ctk.CTkFrame(info_box, fg_color="transparent")
    title_row.pack(fill="x", anchor="w")

    ctk.CTkLabel(
        title_row,
        text=spec.title,
        font=("Consolas", 13, "bold"),
        anchor="w",
    ).pack(side="left")

    if state.is_installed:
        tags = []
        if state.has_int8:
            tags.append("INT8")
        if state.has_fp32:
            tags.append("FP32")
        badge_text = f"✔ [{' / '.join(tags)}]"
        badge_color = ("#2e7d32", "#81c784")
    elif state.has_partial:
        mb_done = state.partial_bytes / (1024 * 1024)
        badge_text = f"⏸ Недокачана ({mb_done:.1f} МБ)"
        badge_color = ("#e65100", "#ffb74d")
    else:
        badge_text = "Не установлена"
        badge_color = ("gray45", "gray60")

    ctk.CTkLabel(
        title_row,
        text=badge_text,
        font=("Consolas", 11, "bold"),
        text_color=badge_color,
        padx=8,
    ).pack(side="left")

    ctk.CTkLabel(
        info_box,
        text=spec.description,
        font=("Arial", 11),
        text_color=("gray35", "gray70"),
        anchor="w",
    ).pack(anchor="w")

    meta_row = ctk.CTkFrame(info_box, fg_color="transparent")
    meta_row.pack(fill="x", anchor="w", pady=(2, 0))

    source_url = spec.get_source_url()
    sha_note = " | 🔒 SHA-256" if spec.sha256 else ""
    source_btn = ctk.CTkButton(
        meta_row,
        text=f"🔗 Hugging Face{sha_note}",
        width=20,
        height=20,
        font=("Consolas", 10, "underline"),
        fg_color="transparent",
        hover_color=("gray85", "#383838"),
        text_color=("#1565C0", "#64b5f6"),
        anchor="w",
        command=lambda u=source_url: webbrowser.open(u),
    )
    source_btn.pack(side="left")
    attach_tooltip(
        source_btn,
        f"Открыть официальный источник в браузере:\n{source_url}\n(Целостность проверяется по SHA-256 из stt_models_manifest.json)",
    )

    lic_lbl = ctk.CTkLabel(
        meta_row,
        text=f"📜 {spec.license_name}",
        font=("Consolas", 10, "bold"),
        text_color=("gray40", "gray65"),
        padx=8,
    )
    lic_lbl.pack(side="left")
    attach_tooltip(
        lic_lbl,
        f"Лицензия: {spec.license_name} License\nАвторы: {spec.authors}\nПодробнее см. в файле THIRD_PARTY_NOTICES.md",
    )

    # Правая колонка: создаём контейнер кнопок ТОЛЬКО если есть доступные действия
    has_actions = state.has_partial or (not state.is_installed) or (not state.has_fp32)
    if not has_actions:
        full_lbl = ctk.CTkLabel(
            card,
            text="✔ Полная",
            font=("Consolas", 11, "bold"),
            text_color=("#2e7d32", "#81c784"),
            padx=10,
        )
        full_lbl.grid(row=0, column=2, padx=(4, 10), pady=8, sticky="e")
        attach_tooltip(full_lbl, "Скачаны обе версии весов (INT8 и FP32), SHA-256 подтверждён")
        return

    actions_box = ctk.CTkFrame(card, fg_color="transparent", height=30)
    actions_box.grid(row=0, column=2, padx=(4, 10), pady=8, sticky="e")

    btn_state = "disabled" if is_downloading else "normal"

    if state.has_partial:
        resume_btn = ctk.CTkButton(
            actions_box,
            text="▶ Продолжить",
            width=118,
            height=30,
            font=("Arial", 11, "bold"),
            fg_color="#e65100",
            hover_color="#bf360c",
            state=btn_state,
            command=lambda s=state: on_start_download(s, False),
        )
        resume_btn.pack(side="left")
        attach_tooltip(resume_btn, "Продолжить загрузку модели с места обрыва (с проверкой SHA-256)")
    elif not state.is_installed:
        int8_btn = ctk.CTkButton(
            actions_box,
            text="⬇ INT8",
            width=74,
            height=30,
            font=("Arial", 11, "bold"),
            fg_color="#1565C0",
            hover_color="#0D47A1",
            state=btn_state,
            command=lambda s=state: on_start_download(s, False),
        )
        int8_btn.pack(side="left", padx=(0, 4))
        attach_tooltip(int8_btn, "Скачать быструю квантованную версию (~235 МБ) с проверкой SHA-256")

        full_btn = ctk.CTkButton(
            actions_box,
            text="⬇ Полная",
            width=82,
            height=30,
            font=("Arial", 11, "bold"),
            fg_color="#00695C",
            hover_color="#004D40",
            state=btn_state,
            command=lambda s=state: on_start_download(s, True),
        )
        full_btn.pack(side="left")
        attach_tooltip(full_btn, "Скачать обе версии весов: INT8 + FP32 (~1.15 ГБ) с проверкой SHA-256")
    elif not state.has_fp32:
        add_fp32_btn = ctk.CTkButton(
            actions_box,
            text="⬇ + FP32",
            width=82,
            height=30,
            font=("Arial", 11, "bold"),
            fg_color="#37474F",
            hover_color="#263238",
            state=btn_state,
            command=lambda s=state: on_start_download(s, True),
        )
        add_fp32_btn.pack(side="left")
        attach_tooltip(add_fp32_btn, "Докачать полные веса FP32 (~920 МБ) с проверкой SHA-256")
