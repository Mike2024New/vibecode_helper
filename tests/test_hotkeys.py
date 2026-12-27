from vibecode_helper.ui.hotkeys_dialog import (
    AVAILABLE_HOTKEYS,
    DEFAULT_HOTKEYS,
    HOTKEY_ACTIONS_SPEC,
)
from vibecode_helper.ui.tooltips import format_hotkey_hint


def test_default_hotkeys_are_valid_and_unique():
    action_keys = [spec[0] for spec in HOTKEY_ACTIONS_SPEC]
    assert set(action_keys) == set(DEFAULT_HOTKEYS.keys())

    combos = list(DEFAULT_HOTKEYS.values())
    assert len(combos) == len(set(combos)), "Дефолтные горячие клавиши не должны дублироваться"

    for combo in combos:
        assert combo in AVAILABLE_HOTKEYS
        assert combo != "Отключено"


def test_format_hotkey_hint_reflects_config():
    class _DummyApp:
        def __init__(self):
            self.hotkeys = dict(DEFAULT_HOTKEYS)

    app = _DummyApp()
    assert format_hotkey_hint(app, "toggle_compact", "Ctrl+M") == " [Ctrl+M]"

    app.hotkeys["toggle_compact"] = "F4"
    assert format_hotkey_hint(app, "toggle_compact", "Ctrl+M") == " [F4]"

    app.hotkeys["toggle_compact"] = "Отключено"
    assert format_hotkey_hint(app, "toggle_compact", "Ctrl+M") == ""
