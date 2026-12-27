# </> VibeCode Helper

![Интерфейс VibeCode Helper](docs/images/main.PNG)

Портативная desktop-утилита на **Python + CustomTkinter** для комфортного «вайбкодинга» с чат-версиями ИИ (ChatGPT, Claude, Gemini и др.) без платных IDE-агентов.

Позволяет в один клик **собирать контекст проекта (ASCII-дерево + код файлов)** по отдельным шаблонам, **группой выбранных плашек** или **точечно по списку файлов из ответа ИИ (`🎯 Файлы`)** в виде текста или готового `.txt`-файла (с опциональным подмешиванием активных промптов), готовить запросы во встроенном **блокноте (`📝 Блокнот`) с локальным голосовым вводом STT (`🎙` GigaAM ONNX, автозагрузкой с докачкой, toggle и Push-to-Talk)**, живой статистикой и отправкой файлом, сворачивать окно в **компактный мини-режим с авто-ловушкой (`⚡`)**, управлять режимами через **настраиваемые горячие клавиши** и в **пакетном режиме (`📦`) раскладывать сразу все файлы из ответа ИИ** с единым откатом кластера.

## Навигация по документации

* **[Обзор всех функций и фишек](docs/FEATURES.md)** — пакетный режим мульти-вставки (`📦`) с кластерным откатом, блочные теги `start`/`file`/`end`, авто-ловушка буфера (`⚡`), компактный мини-режим (`🗕`), конструктор контекста с групповым копированием, точечный выбор файлов (`🎯 Файлы`), вкладка мини-промптов, анализатор токенов, встроенный блокнот (`📝 Блокнот`) с голосовым вводом GigaAM (`🎙`) и настраиваемые горячие клавиши.
* **[Установка, запуск, тесты и сборка `.exe`](docs/BUILD_AND_USAGE.md)** — команды для `uv`, подключение или автоматическая загрузка моделей STT в папку `models/`, запуск автотестов `pytest` (включая GUI smoke-тест), упаковка портативного релиза через `build.py` и сценарий работы в проекте.

## Быстрый старт (`uv`)

1. Синхронизация зависимостей: `uv sync`
2. Запуск из исходников: `uv run main.py`
3. Запуск автотестов: `uv run pytest -v`
4. Сборка автономного `.exe` (с предварительным прогоном тестов): `uv run build.py` (готовый пакет появится в `release/VibeCodeHelper/`)

## Структура репозитория

* `main.py` — точка входа в приложение.
* `build.py` — скрипт автоматической сборки `.exe` с прогоном тестов и генерацией иконки `app.ico`.
* `pyproject.toml` — конфигурация и зависимости проекта (`uv`).
* `vibecode_helper/` — ядро и модули приложения:
  * `config.py` — пути, дефолтные пресеты, системный промпт, стоп-фразы разрыва разметки и глобальные исключения.
  * `marker_parser.py` — быстрый парсер одиночных и пакетных блоков `<VibeCodeHelper.start>` / `<VibeCodeHelper.file:...>` / `<VibeCodeHelper.end>` с очисткой внешнего текста и тегов.
  * `file_ops.py` — безопасная запись/удаление файлов и валидация путей внутри корня проекта.
  * `tree_builder.py` — однопроходный обход директории с предкомпилированными масками `*` и генерация ASCII-дерева.
  * `specific_files.py` — парсер существующих относительных путей из текста ответа ИИ и сборка точечного контекста с кэшированием чтения.
  * `context_builder.py` — сборка одиночного и группового контекста без дублирования файлов.
  * `token_estimator.py` — быстрый подсчёт токенов (с учётом кириллицы и кода) без лишних аллокаций памяти.
  * `stt_engine.py` — локальный движок записи с микрофона (`sounddevice`) и распознавания речи через `onnx-asr` (модели GigaAM из папки `models/`).
  * `stt_downloader.py` — встроенный загрузчик моделей GigaAM с Hugging Face с поддержкой HTTP Range-докачки и паузы.
  * `clipboard_files.py` — упаковка контекста во временный `.txt` и передача в буфер Windows как файла (`CF_HDROP`).
  * `history.py` — стек истории одиночных и пакетных операций для мгновенного отката изменений.
  * `logger_setup.py` — настройка `loguru` и автообновление `.gitignore`.
  * `ui/` — графический интерфейс, разделённый по вкладкам, карточкам, диалогам и обработчикам (`app.py`, `window_state.py`, `window_modes.py`, `mini_bar.py`, `auto_watch.py`, `tooltips.py`, `hotkey_bindings.py`, `hotkeys_dialog.py`, `tab_main.py`, `main_actions.py`, `history_card.py`, `corrupt_dialog.py`, `tab_context.py`, `context_widgets.py`, `context_actions.py`, `context_copy.py`, `context_stats_worker.py`, `context_card.py`, `preset_dialog.py`, `specific_files_dialog.py`, `specific_files_widgets.py`, `tab_prompts.py`, `prompt_card.py`, `prompt_dialog.py`, `tab_tokens.py`, `tokens_widgets.py`, `tab_notepad.py`, `notepad_widgets.py`, `notepad_stt.py`, `stt_model_dialog.py`, `stt_model_card.py`, `tab_settings.py`, `settings_widgets.py`).
* `tests/` — модульные автотесты и GUI smoke-тест на `pytest` (`test_file_ops.py`, `test_history.py`, `test_context_builder.py`, `test_prompts.py`, `test_gitignore.py`, `test_stt_engine.py`, `test_stt_downloader.py`, `test_hotkeys.py`, `test_smoke.py`).
* `docs/` — подробная документация по работе и сборке.
