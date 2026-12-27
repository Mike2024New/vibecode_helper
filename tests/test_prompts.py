from vibecode_helper.config import DEFAULT_PROMPTS
from vibecode_helper.ui.prompt_card import format_selected_prompts
from vibecode_helper.ui.window_state import WindowStateMixin


class _DummyState(WindowStateMixin):
    pass


def test_format_selected_prompts():
    prompts = [
        {"name": "Теги", "text": "Используй start, file и end", "enabled": True, "is_system": True},
        {"name": "Выключенный", "text": "Игнорировать", "enabled": False, "is_system": False},
        {"name": "Полный код", "text": "Без пропусков", "enabled": True, "is_system": False},
    ]

    result, count = format_selected_prompts(prompts)
    assert count == 2
    assert result.startswith("----------------------------------------------\nVibeCodeHelper (prompts):")
    assert "1. [Теги]: Используй start, file и end" in result
    assert "2. [Полный код]: Без пропусков" in result
    assert "Выключенный" not in result
    assert result.endswith("----------------------------------------------")


def test_format_selected_prompts_empty():
    prompts = [
        {"name": "Выключенный", "text": "Текст", "enabled": False},
    ]
    result, count = format_selected_prompts(prompts)
    assert count == 0
    assert result == ""


def test_default_system_prompt_structure():
    assert len(DEFAULT_PROMPTS) >= 1
    sys_prompt = DEFAULT_PROMPTS[0]
    assert sys_prompt["id"] == "sys_file_marker"
    assert sys_prompt["is_system"] is True
    assert sys_prompt["enabled"] is True
    assert "<VibeCodeHelper.start>" in sys_prompt["text"]
    assert "<VibeCodeHelper.file:" in sys_prompt["text"]
    assert "<VibeCodeHelper.end>" in sys_prompt["text"]


def test_ensure_system_prompts_restores_missing_and_updates_text():
    state = _DummyState()

    # 1. Если в конфиге остались только пользовательские промпты — системный восстановится в начало
    custom_only = [
        {"name": "Мой промпт", "text": "Пиши тесты", "enabled": True, "is_system": False}
    ]
    restored = state._ensure_system_prompts(custom_only)
    assert len(restored) == 2
    assert restored[0]["id"] == "sys_file_marker"
    assert restored[0]["is_system"] is True
    assert restored[1]["name"] == "Мой промпт"

    # 2. Если в старом presets.json был старый текст системного промпта и enabled=False —
    # текст обновится до актуального с тегами, а флаг enabled=False сохранится
    outdated_sys = [
        {
            "id": "sys_file_marker",
            "name": "Старое название",
            "text": "Старый текст ~VibeCodeHelper.file:...~",
            "enabled": False,
            "is_system": True,
        }
    ]
    preserved = state._ensure_system_prompts(outdated_sys)
    assert len(preserved) == 1
    assert preserved[0]["enabled"] is False
    assert "<VibeCodeHelper.start>" in preserved[0]["text"]
    assert "<VibeCodeHelper.end>" in preserved[0]["text"]
