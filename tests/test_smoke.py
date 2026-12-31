import json
import sys
from pathlib import Path
from tkinter import TclError
import pytest

from vibecode_helper.ui import app as app_module
from vibecode_helper.ui.app import CodePasterApp
from vibecode_helper.ui.hotkey_bindings import (
    MAIN_TABS,
    TAB_CONTEXT,
    TAB_MAIN,
    TAB_NOTEPAD,
    TAB_SCRIPTS,
    TAB_SETTINGS,
    TAB_TESTS,
)
from vibecode_helper.ui.hotkeys_dialog import HotkeysDialog
from vibecode_helper.ui.specific_files_dialog import SpecificFilesDialog
from vibecode_helper.ui.stt_model_dialog import STTModelDialog

T_START = "<VibeCodeHelper." + "start>"
T_END = "<VibeCodeHelper." + "end>"


def _t_file(p: str) -> str:
    return "<VibeCodeHelper." + f"file:{p}>"


def test_app_smoke_startup_tabs_and_compact_mode(tmp_path: Path, monkeypatch):
    """Smoke-тест: GUI, 6 вкладок, режимы, пакеты, блокнот, STT и горячие клавиши."""
    fake_entry = tmp_path / "main.py"
    (tmp_path / "sample.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "app.log").write_text("INFO ok\n", encoding="utf-8")

    m_multi = tmp_path / "models" / "gigaam-multilingual-ctc-onnx"
    m_multi.mkdir(parents=True)
    (m_multi / "multilingual_ctc.int8.onnx").write_bytes(b"fake")

    m_v3 = tmp_path / "models" / "gigaam-v3-e2e-ctc"
    m_v3.mkdir(parents=True)
    (m_v3 / "v3_e2e_ctc.onnx").write_bytes(b"fake")

    monkeypatch.setattr(app_module, "get_app_executable_path", lambda: fake_entry)

    try:
        application = CodePasterApp()
    except TclError as exc:
        pytest.skip(f"Графический дисплей недоступен в текущем окружении: {exc}")

    try:
        application.update()

        # 1. Проверяем все 6 вкладок и быстрое переключение Ctrl+1..6 (включая реальные события Tk с NumLock)
        for idx, tab_name in enumerate(MAIN_TABS):
            assert application.switch_to_tab_index(idx) is True
            assert application.tabview.get() == tab_name
            application.update()

        application.event_generate("<Control-Key-3>", state=0x4 | 0x8)
        application.update()
        assert application.tabview.get() == MAIN_TABS[2]

        application.event_generate("<Control-Key-1>", state=0x4 | 0x8)
        application.update()
        assert application.tabview.get() == TAB_MAIN

        # 2. Переходим в компактный мини-режим и проверяем, что Ctrl+2 не срабатывает в мини-баре
        application.tabview.set(TAB_MAIN)
        application.toggle_compact_mode()
        application.update()
        assert application.is_compact_mode is True
        assert application.switch_to_tab_index(1) is False

        # 3. Проверяем работу авто-ловушки буфера с тегами
        application.clipboard_clear()
        application.clipboard_append("старый текст без маркера")
        application.update()

        application.toggle_auto_watch()
        assert application.is_auto_watch is True

        application.clipboard_clear()
        application.clipboard_append(
            f"# {T_START}\n"
            f"# {_t_file('auto_created.py')}\n"
            "print(42)\n"
            f"# {T_END}\n"
        )
        application.update()
        application._poll_clipboard_for_marker()
        application.update()

        created_file = tmp_path / "auto_created.py"
        assert created_file.exists()
        assert created_file.read_text(encoding="utf-8") == "print(42)\n"

        application.toggle_auto_watch()
        assert application.is_auto_watch is False

        application.toggle_compact_mode()
        application.update()
        assert application.is_compact_mode is False

        # 4. Проверяем пакетный режим (мульти-вставка + единый кластер отката)
        application.toggle_batch_mode()
        assert application.is_batch_mode is True

        multi_clip = (
            "Комментарий до:\n"
            f"# {T_START}\n"
            f"# {_t_file('batch_one.py')}\n"
            "a = 1\n"
            f"# {T_END}\n"
            "Текст между файлами\n"
            f"# {T_START}\n"
            f"# {_t_file('sub/batch_two.py')}\n"
            "b = 2\n"
            f"# {T_END}\n"
        )
        application.clipboard_clear()
        application.clipboard_append(multi_clip)
        application.update()
        application.paste_code_to_file()
        application.update()

        assert (tmp_path / "batch_one.py").read_text(encoding="utf-8") == "a = 1\n"
        assert (tmp_path / "sub" / "batch_two.py").read_text(encoding="utf-8") == "b = 2\n"
        assert application.history.entries[0].action_type == "BATCH"
        assert "[чтение мульти 📦]" in application.log_box.get("1.0", "end")

        application.on_revert_history_entry(application.history.entries[0])
        assert not (tmp_path / "batch_one.py").exists()
        assert not (tmp_path / "sub" / "batch_two.py").exists()

        application.toggle_batch_mode()
        assert application.is_batch_mode is False

        # 5. Проверяем живой поиск шаблонов (с *), групповой выбор плашек и окно точечных файлов
        application.tabview.set(TAB_CONTEXT)
        application.update()
        assert len(application.presets) >= 2

        application.preset_search_entry.insert(0, "*лог*")
        application.on_preset_search_changed()
        application.update()
        assert application.preset_stat_labels[0] is None
        assert application.preset_stat_labels[1] is not None

        application.clear_preset_search()
        application.update()
        assert application.preset_stat_labels[0] is not None

        application.toggle_preset_selected(0, True)
        application.toggle_preset_selected(1, True)
        application.update()

        assert application.group_copy_text_btn.cget("text") == "📋 Текст (2)"
        assert application.group_copy_file_btn.cget("text") == "📄 Файл (2)"
        assert bool(application.save_group_tag_btn.winfo_ismapped()) is True
        assert bool(application.clear_selection_btn.winfo_ismapped()) is True

        # Проверяем сохранение и применение тег-группы плашек
        application.preset_groups = [
            {
                "name": "Базовая связка",
                "preset_names": [
                    application.presets[0]["name"],
                    application.presets[1]["name"],
                ],
            }
        ]
        application.clear_all_preset_selections()
        assert bool(application.save_group_tag_btn.winfo_ismapped()) is False
        assert bool(application.clear_selection_btn.winfo_ismapped()) is False

        from vibecode_helper.ui.group_info_dialog import PresetGroupInfoDialog

        grp_dlg = PresetGroupInfoDialog(application, 0, application.preset_groups[0])
        application.update()
        grp_dlg._apply_and_close()
        assert application.presets[0]["selected"] is True
        assert application.presets[1]["selected"] is True

        application.copy_selected_group(as_file=False)
        application.update()
        copied_group = application.clipboard_get()
        assert "ГРУППА ШАБЛОНОВ (2):" in copied_group
        assert "sample.py" in copied_group
        assert "app.log" in copied_group

        spec_dlg = SpecificFilesDialog(application)
        spec_dlg.input_box.insert("1.0", "Не хватает файлов sample.py и missing.py")
        spec_dlg.copy_detected_files(as_file=False)
        application.update()
        copied_specific = application.clipboard_get()
        assert "Точечный выбор файлов (1 шт.)" in copied_specific
        assert "ФАЙЛ: sample.py" in copied_specific

        # 6. Проверяем вкладку «📝 Блокнот» и окно выбора моделей STT
        application.tabview.set(TAB_NOTEPAD)
        application.update()

        stt_dlg = STTModelDialog(application)
        assert len(stt_dlg.models) == 2
        stt_dlg.selected_model_var.set("gigaam-multilingual-ctc-onnx")
        stt_dlg.quant_switch.set("🎯 FP32 (точнее)")
        stt_dlg.on_apply()
        assert application.stt_model == "gigaam-multilingual-ctc-onnx"
        assert application.stt_prefer_int8 is False

        application._insert_recognized_text_at_cursor("Привет из GigaAM")
        assert "Привет из GigaAM" in application.notepad_textbox.get("1.0", "end-1c")

        application.clipboard_clear()
        application.clipboard_append("Черновик задачи для ИИ")
        application.update()

        application.paste_clipboard_to_notepad()
        assert "Черновик задачи для ИИ" in application.notepad_textbox.get("1.0", "end-1c")
        assert "ток." in application.notepad_stats_label.cget("text")

        application.append_prompts_to_notepad()
        notepad_full = application.notepad_textbox.get("1.0", "end-1c")
        assert "VibeCodeHelper (prompts):" in notepad_full

        application.copy_notepad_content(as_file=False)
        application.update()
        assert "Черновик задачи для ИИ" in application.clipboard_get()

        if sys.platform == "win32":
            application.copy_notepad_content(as_file=True)
            application.update()
            copies_dir = tmp_path / "copies"
            assert copies_dir.exists()
            assert any(p.name.startswith("notepad_note_") for p in copies_dir.iterdir())

        application.clear_notepad()
        assert application.notepad_textbox.get("1.0", "end-1c") == ""
        assert application.notepad_stats_label.cget("text").startswith("≈ 0 ток.")

        # 7. Проверяем диалог настройки горячих клавиш и защиту от конфликтов
        application.tabview.set(TAB_SETTINGS)
        application.update()

        hk_dlg = HotkeysDialog(application)
        # Попытка назначить одну комбинацию на два действия должна отклоняться
        hk_dlg.option_menus["toggle_compact"].set("F4")
        hk_dlg.option_menus["toggle_batch"].set("F4")
        hk_dlg.on_save()
        assert hk_dlg.winfo_exists()
        assert "Конфликт" in hk_dlg.status_label.cget("text")

        # Уникальная комбинация сохраняется и закрывает окно
        hk_dlg.option_menus["toggle_batch"].set("F8")
        hk_dlg.on_save()
        assert application.hotkeys["toggle_compact"] == "F4"
        assert application.hotkeys["toggle_batch"] == "F8"

        # 8. Проверяем дефолт «💬 + Промпты» (True), переключение и тост у курсора
        assert application.include_prompts_in_context is True
        application.include_prompts_var.set(False)
        application.on_toggle_include_prompts()
        assert application.include_prompts_in_context is False
        application.include_prompts_var.set(True)
        application.on_toggle_include_prompts()
        assert application.include_prompts_in_context is True

        assert application.cursor_toast_enabled is True
        from vibecode_helper.ui.cursor_toast import show_cursor_toast

        show_cursor_toast(
            application,
            "Тестовый тост с ошибкой",
            level="error",
            duration_ms=5000,
            error_report="Не удалось скопировать файлы:\n- demo.py  - фрагмент search не найден пришли весь файл полностью",
        )
        application.update()
        assert application._cursor_toast_manager._win is not None
        application._cursor_toast_manager.close()
        application.update()

        application.change_cursor_toast_seconds(7)
        application._commit_cursor_toast_seconds()
        assert application.cursor_toast_seconds == 7.0

        application.cursor_toast_var.set(False)
        application.toggle_cursor_toast_setting()
        assert application.cursor_toast_enabled is False

        application.change_theme("🌊 Океан")
        assert application.appearance_mode == "ocean"

        # Проверяем, что при уходе со вкладки «📦 Контекст» все галочки плашек снимаются
        application.tabview.set(TAB_CONTEXT)
        application.toggle_preset_selected(0, True)
        application.toggle_preset_selected(1, True)
        assert application.presets[0]["selected"] is True
        application.tabview.set(TAB_MAIN)
        application.on_tab_changed()
        assert application.presets[0]["selected"] is False
        assert application.presets[1]["selected"] is False

        # Проверяем работу нижнего монитора ресурсов (CPU / RAM / SSD / История / STT)
        status_text = application._resource_monitor.collect_status_text()
        assert "CPU:" in status_text
        assert "RAM:" in status_text
        assert "SSD" in status_text
        assert "История:" in status_text

        # Проверяем вкладку «⁶ 🧪 Тесты» (плашки профилей, выбор группы)
        application.tabview.set(TAB_TESTS)
        assert len(application.test_profiles) >= 1
        application.toggle_test_profile_selected(0, True)
        application.update()
        assert application.run_tests_group_btn.winfo_manager() == "pack"
        assert application.clear_tests_sel_btn.winfo_manager() == "pack"

        # Проверяем вкладку «⁷ ⚡ Скрипты» (добавление, выбор и сохранение)
        application.tabview.set(TAB_SCRIPTS)
        application.scripts = [
            {
                "name": "Echo Demo",
                "work_dir": ".",
                "executable": "",
                "command": "echo hello",
                "selected": False,
            }
        ]
        application.render_script_cards()
        application.toggle_script_selected(0, True)
        application.update()
        assert application.run_scripts_group_btn.winfo_manager() == "pack"
        assert application.clear_scripts_sel_btn.winfo_manager() == "pack"

        # 9. Снова включаем мини-режим перед закрытием, чтобы проверить защиту геометрии
        application.toggle_compact_mode()
        application.update()

        assert any(p.get("is_system") for p in application.prompts)
    finally:
        application.on_closing()

    presets_file = tmp_path / "presets.json"
    assert presets_file.exists()
    saved_data = json.loads(presets_file.read_text(encoding="utf-8"))
    assert saved_data["include_prompts_in_context"] is True
    assert saved_data["cursor_toast_enabled"] is False
    assert saved_data["cursor_toast_seconds"] == 7.0
    assert saved_data["appearance_mode"] == "ocean"
    assert saved_data["stt_model"] == "gigaam-multilingual-ctc-onnx"
    assert saved_data["stt_prefer_int8"] is False
    assert saved_data["hotkeys"]["toggle_compact"] == "F4"
    assert saved_data["hotkeys"]["toggle_batch"] == "F8"
    assert saved_data["presets"][0]["selected"] is False
    assert saved_data["presets"][1]["selected"] is False
    assert len(saved_data["preset_groups"]) == 1
    assert saved_data["preset_groups"][0]["name"] == "Базовая связка"
    assert len(saved_data["scripts"]) == 1
    assert saved_data["scripts"][0]["name"] == "Echo Demo"
    assert not str(saved_data.get("window_geometry", "")).startswith("370x110")
