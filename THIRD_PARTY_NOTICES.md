# Third-Party Models & Open-Source Software Notices

VibeCode Helper использует сторонние модели машинного обучения и библиотеки с открытым исходным кодом. Мы выражаем благодарность их авторам и приводим сведения об их лицензиях.

---

## 1. Модели распознавания речи (Speech-to-Text)

### GigaAM (Giga Acoustic Model — v3 E2E CTC & Multilingual CTC)
* **Авторы оригинальных моделей:** SberDevices / SaluteDevelopers (`ai-sage`)
  * Репозиторий: <https://github.com>
  * Hugging Face: <https://huggingface.co>
* **ONNX-конвертация и адаптация для `onnx-asr`:** Ilya Stupakov (`istupakov`)
  * Репозитории моделей:
    * <https://huggingface.co>
    * <https://huggingface.co>
* **Лицензия:** MIT License

```text
MIT License

Copyright (c) 2024-2026 SaluteDevelopers / ai-sage (GigaAM)
Copyright (c) 2025-2026 Ilya Stupakov (ONNX conversion)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## 2. Сторонние Python-библиотеки

| Компонент | Назначение | Ссылка | Лицензия |
| :--- | :--- | :--- | :--- |
| **CustomTkinter** | Современный UI-фреймворк поверх Tkinter | <https://github.com> | MIT License |
| **CTkToolTip** | Всплывающие подсказки для виджетов | <https://github.com> | MIT License |
| **onnx-asr** | Локальный инференс ASR-моделей на ONNX | <https://github.com> | MIT License |
| **ONNX Runtime** | Кроссплатформенный движок выполнения ONNX | <https://github.com> | MIT License |
| **python-sounddevice** | Захват аудио с микрофона через PortAudio | <https://github.com> | MIT License |
| **NumPy** | Обработка аудиомассивов | <https://numpy.org> | BSD-3-Clause |
| **Loguru** | Структурированное логирование | <https://github.com> | MIT License |
| **Pillow** | Генерация иконки приложения `.ico` | <https://python-pillow.org> | HPND License |
