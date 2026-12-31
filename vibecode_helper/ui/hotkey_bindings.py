from .hotkeys_dialog import AVAILABLE_HOTKEYS, DEFAULT_HOTKEYS

TAB_MAIN = "¹ Главная"
TAB_CONTEXT = "² 📦 Контекст"
TAB_PROMPTS = "³ 💬 Промпты"
TAB_TOKENS = "⁴ 📊 Токены"
TAB_NOTEPAD = "⁵ 📝 Блокнот"
TAB_SCRIPTS = "⁶ ⚡ Скрипты"
TAB_SETTINGS = "⁷ ⚙ Настройки"
TAB_HELP = "⁸ 📖 Справочник"

MAIN_TABS: tuple[str, ...] = (
    TAB_MAIN,
    TAB_CONTEXT,
    TAB_PROMPTS,
    TAB_TOKENS,
    TAB_NOTEPAD,
    TAB_SCRIPTS,
    TAB_SETTINGS,
    TAB_HELP,
)

_DIGIT_KEYCODES: dict[int, int] = {
    49: 0,  # '1'
    50: 1,  # '2'
    51: 2,  # '3'
    52: 3,  # '4'
    53: 4,  # '5'
    54: 5,  # '6'
    55: 6,  # '7'
    56: 7,  # '8'
    97: 0,  # Numpad 1
    98: 1,  # Numpad 2
    99: 2,  # Numpad 3
    100: 3,  # Numpad 4
    101: 4,  # Numpad 5
    102: 5,  # Numpad 6
    103: 6,  # Numpad 7
    104: 7,  # Numpad 8
}


class HotkeysBindingMixin:
    """Обработка универсальных горячих клавиш, режимов окна и Push-to-Talk."""

    def switch_to_tab_index(self, tab_index: int) -> bool:
        """Переключает на вкладку с номером tab_index (0..5) по Ctrl+1..6."""
        if not (0 <= tab_index < len(MAIN_TABS)):
            return False
        if getattr(self, "is_compact_mode", False):
            return False
        if not hasattr(self, "tabview"):
            return False
        try:
            if self.grab_current() is not None:
                return False
        except Exception:
            pass

        target_tab = MAIN_TABS[tab_index]
        if self.tabview.get() != target_tab:
            self.tabview.set(target_tab)
            if hasattr(self, "on_tab_changed"):
                self.on_tab_changed()
        return True

    def _is_focus_in_notepad(self) -> bool:
        """Проверяет, стоит ли курсор (фокус ввода) сейчас в поле блокнота."""
        if not hasattr(self, "notepad_textbox"):
            return False
        focused = self.focus_get()
        if focused is None:
            return False
        inner_text = getattr(self.notepad_textbox, "_textbox", None)
        return focused is self.notepad_textbox or focused is inner_text

    def _matches_hotkey_label(self, event, hk_label: str) -> bool:
        spec = AVAILABLE_HOTKEYS.get(hk_label)
        if not spec or spec[0] == "disabled":
            return False

        mod, target_code, target_sym = spec
        keysym = str(getattr(event, "keysym", "")).lower()
        code = int(getattr(event, "keycode", 0))

        key_ok = code == target_code or (target_sym and keysym == target_sym)
        if not key_ok:
            return False

        ctrl_down = bool(event.state & 0x4)
        shift_down = bool(event.state & 0x1)
        alt_down = bool(event.state & 0x20000) or bool(event.state & 0x8)

        if mod == "ctrl":
            return ctrl_down and not shift_down
        if mod == "ctrl+shift":
            return ctrl_down and shift_down
        if mod == "alt":
            return alt_down and not ctrl_down
        if mod == "none":
            return not ctrl_down and not shift_down and not alt_down
        return False

    def _matches_action_hotkey(self, event, action_key: str) -> bool:
        hk_map = getattr(self, "hotkeys", DEFAULT_HOTKEYS)
        hk_label = hk_map.get(action_key, DEFAULT_HOTKEYS.get(action_key, "Отключено"))
        return self._matches_hotkey_label(event, hk_label)

    def _is_stt_ptt_release_key(self, event) -> bool:
        hk_map = getattr(self, "hotkeys", DEFAULT_HOTKEYS)
        hk_label = hk_map.get("stt_ptt", DEFAULT_HOTKEYS["stt_ptt"])
        spec = AVAILABLE_HOTKEYS.get(hk_label)
        if not spec or spec[0] == "disabled":
            return False

        mod, target_code, target_sym = spec
        keysym = str(getattr(event, "keysym", "")).lower()
        code = int(getattr(event, "keycode", 0))

        if code == target_code or (target_sym and keysym == target_sym):
            return True
        if "ctrl" in mod and (code in (17, 162, 163) or "control" in keysym):
            return True
        if "shift" in mod and (code in (16, 160, 161) or "shift" in keysym):
            return True
        if "alt" in mod and (code in (18, 164, 165) or "alt" in keysym):
            return True
        return False

    def bind_universal_hotkeys(self):
        self._ptt_release_after_id = None

        def on_key_press(event):
            # 1. Push-to-Talk (работает ТОЛЬКО когда курсор находится в поле блокнота)
            if self._is_focus_in_notepad() and self._matches_action_hotkey(event, "stt_ptt"):
                if self._ptt_release_after_id is not None:
                    self.after_cancel(self._ptt_release_after_id)
                    self._ptt_release_after_id = None

                if (
                    hasattr(self, "start_stt_recording")
                    and not getattr(self, "_stt_ptt_active", False)
                    and not self.stt_engine.is_recording
                ):
                    self.start_stt_recording(is_ptt=True)
                return "break"

            # 2. Глобальные горячие клавиши режимов (работают и в полном, и в мини-режиме)
            if self._matches_action_hotkey(event, "toggle_compact"):
                if hasattr(self, "toggle_compact_mode"):
                    self.toggle_compact_mode()
                return "break"

            if self._matches_action_hotkey(event, "toggle_batch"):
                if hasattr(self, "toggle_batch_mode"):
                    self.toggle_batch_mode()
                return "break"

            if self._matches_action_hotkey(event, "toggle_auto_watch"):
                if hasattr(self, "toggle_auto_watch"):
                    self.toggle_auto_watch()
                return "break"

            if self._matches_action_hotkey(event, "toggle_pin"):
                if hasattr(self, "toggle_pin"):
                    self.toggle_pin()
                return "break"

            # 3. Быстрое переключение вкладок: Ctrl+1 .. Ctrl+8
            ctrl_down = bool(event.state & 0x4)
            shift_down = bool(event.state & 0x1)
            alt_down = bool(event.state & 0x20000)
            if ctrl_down and not shift_down and not alt_down:
                code = int(getattr(event, "keycode", 0))
                sym = str(getattr(event, "keysym", ""))
                tab_idx = _DIGIT_KEYCODES.get(code)
                if tab_idx is None and sym in ("1", "2", "3", "4", "5", "6", "7", "8"):
                    tab_idx = int(sym) - 1
                if tab_idx is not None:
                    self.switch_to_tab_index(tab_idx)
                    return "break"

            # 4. Универсальные буферные хоткеи для нелатинской раскладки (на EN срабатывает штатный Tk)
            if ctrl_down and not alt_down:
                sym_low = str(getattr(event, "keysym", "")).lower()
                if event.keycode == 86 and sym_low != "v":
                    event.widget.event_generate("<<Paste>>")
                    return "break"
                elif event.keycode == 67 and sym_low != "c":
                    event.widget.event_generate("<<Copy>>")
                    return "break"
                elif event.keycode == 65 and sym_low != "a":
                    event.widget.event_generate("<<SelectAll>>")
                    return "break"

        def on_key_release(event):
            if not getattr(self, "_stt_ptt_active", False):
                return
            if not self._is_stt_ptt_release_key(event):
                return

            if self._ptt_release_after_id is not None:
                self.after_cancel(self._ptt_release_after_id)
            self._ptt_release_after_id = self.after(70, self._finalize_ptt_release)

        for idx, digit in enumerate(("1", "2", "3", "4", "5", "6", "7", "8")):
            self.bind_all(
                f"<Control-Key-{digit}>",
                lambda _e, i=idx: (self.switch_to_tab_index(i), "break")[1],
            )

        self.bind_all("<KeyPress>", on_key_press)
        self.bind_all("<KeyRelease>", on_key_release)

    def _finalize_ptt_release(self):
        self._ptt_release_after_id = None
        if getattr(self, "_stt_ptt_active", False) and hasattr(
            self, "stop_stt_recording_and_transcribe"
        ):
            self.stop_stt_recording_and_transcribe()
