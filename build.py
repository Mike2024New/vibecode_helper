import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw

APP_NAME = "VibeCodeHelper"
ENTRY_SCRIPT = "main.py"
ICON_NAME = "app.ico"


def generate_default_icon(icon_path: Path):
    """Генерирует фирменную .ico иконку для VibeCode Helper (скруглённый квадрат + символ </>)."""
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle(
        [(16, 16), (240, 240)],
        radius=52,
        fill="#1565C0",
        outline="#64B5F6",
        width=8,
    )

    draw.line([(92, 84), (50, 128), (92, 172)], fill="#FFFFFF", width=18, joint="curve")
    draw.line([(164, 84), (206, 128), (164, 172)], fill="#FFFFFF", width=18, joint="curve")
    draw.line([(144, 74), (112, 182)], fill="#81C784", width=16)

    img.save(
        icon_path,
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


def run_tests(project_dir: Path):
    """Запускает автотесты pytest перед сборкой. Прерывает процесс при ошибке."""
    tests_dir = project_dir / "tests"
    if not tests_dir.exists():
        print(" -> Папка tests/ не найдена, пропускаем этап тестирования.")
        return

    cmd = [sys.executable, "-m", "pytest", "-v"]
    result = subprocess.run(cmd, cwd=project_dir)
    if result.returncode != 0:
        print("\n[ОШИБКА] Автотесты не пройдены! Сборка .exe отменена.")
        sys.exit(result.returncode)


def build():
    project_dir = Path(__file__).resolve().parent
    dist_dir = project_dir / "dist"
    build_dir = project_dir / "build"
    spec_file = project_dir / f"{APP_NAME}.spec"
    icon_path = project_dir / ICON_NAME

    release_package_dir = project_dir / "release" / APP_NAME

    print("[1/6] Запуск автотестов (pytest)...")
    run_tests(project_dir)

    print("\n[2/6] Подготовка иконки приложения...")
    if not icon_path.exists():
        generate_default_icon(icon_path)
        print(f" -> Сгенерирована новая иконка: {icon_path.name}")
    else:
        print(f" -> Используется существующая иконка: {icon_path.name}")

    print("[3/6] Очистка предыдущих сборок...")
    for folder in (dist_dir, build_dir, release_package_dir):
        if folder.exists():
            shutil.rmtree(folder)
    if spec_file.exists():
        spec_file.unlink()

    print(f"[4/6] Запуск PyInstaller для {ENTRY_SCRIPT}...")
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconsole",
        "--onefile",
        "--collect-all",
        "customtkinter",
        "--icon",
        str(icon_path),
        "--add-data",
        f"{icon_path};.",
        "--name",
        APP_NAME,
        str(project_dir / ENTRY_SCRIPT),
    ]

    result = subprocess.run(cmd, cwd=project_dir)
    if result.returncode != 0:
        print("[ОШИБКА] Сборка PyInstaller завершилась с ошибкой!")
        sys.exit(result.returncode)

    exe_source = dist_dir / f"{APP_NAME}.exe"
    if not exe_source.exists():
        print(f"[ОШИБКА] Не найден собранный файл: {exe_source}")
        sys.exit(1)

    print(f"[5/6] Упаковка релиза в {release_package_dir}...")
    release_package_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(exe_source, release_package_dir / f"{APP_NAME}.exe")

    print("[6/6] Удаление временных файлов сборки...")
    shutil.rmtree(dist_dir, ignore_errors=True)
    shutil.rmtree(build_dir, ignore_errors=True)
    if spec_file.exists():
        spec_file.unlink()

    print("\n" + "=" * 55)
    print("[ГОТОВО] Все тесты пройдены, пакет для поставки собран:")
    print(f" -> {release_package_dir}")
    print(f"Просто скопируй папку '{APP_NAME}' в корень любого проекта!")
    print("=" * 55)


if __name__ == "__main__":
    build()
