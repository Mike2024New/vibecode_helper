import json
import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw

APP_NAME = "VibeCodeHelper"
ENTRY_SCRIPT = "main.py"
ICON_NAME = "app.ico"
RELEASE_ZIP_NAME = "win_x86_64.zip"

COLLECT_ALL_PACKAGES = (
    "customtkinter",
    "CTkToolTip",
    "onnx_asr",
    "onnxruntime",
    "sounddevice",
)

HIDDEN_IMPORTS = (
    "sounddevice",
    "onnx_asr",
    "numpy",
)

RELEASE_EXTRA_FILES = (
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    "stt_models_manifest.json",
)


def read_project_version(project_dir: Path) -> str:
    toml_path = project_dir / "pyproject.toml"
    if not toml_path.exists():
        return "1.5.0"
    data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    return str(data.get("project", {}).get("version", "1.5.0")).strip()


def sync_version_in_presets(project_dir: Path, version: str):
    presets_path = project_dir / "presets.json"
    if not presets_path.exists():
        return
    try:
        data = json.loads(presets_path.read_text(encoding="utf-8"))
        if data.get("app_version") != version:
            data["app_version"] = version
            presets_path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print(f" -> Обновлена версия в presets.json: v{version}")
    except Exception as e:
        print(f" -> [WARN] Не удалось обновить версию в presets.json: {e}")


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


def create_release_zip(release_package_dir: Path, zip_path: Path):
    """Упаковывает папку release/VibeCodeHelper в архив release/win_x86_64.zip."""
    if zip_path.exists():
        zip_path.unlink()

    release_root = release_package_dir.parent
    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in sorted(release_package_dir.rglob("*")):
            if file_path.is_file():
                arcname = file_path.relative_to(release_root).as_posix()
                zf.write(file_path, arcname=arcname)


def build():
    project_dir = Path(__file__).resolve().parent
    dist_dir = project_dir / "dist"
    build_dir = project_dir / "build"
    spec_file = project_dir / f"{APP_NAME}.spec"
    icon_path = project_dir / ICON_NAME
    toml_path = project_dir / "pyproject.toml"

    release_root = project_dir / "release"
    release_package_dir = release_root / APP_NAME
    release_zip_path = release_root / RELEASE_ZIP_NAME
    version = read_project_version(project_dir)

    print(f"[0/7] Синхронизация версии приложения (v{version})...")
    sync_version_in_presets(project_dir, version)

    print("[1/7] Запуск автотестов (pytest)...")
    run_tests(project_dir)

    print("\n[2/7] Подготовка иконки приложения...")
    if not icon_path.exists():
        generate_default_icon(icon_path)
        print(f" -> Сгенерирована новая иконка: {icon_path.name}")
    else:
        print(f" -> Используется существующая иконка: {icon_path.name}")

    print("[3/7] Очистка предыдущих сборок...")
    for folder in (dist_dir, build_dir, release_package_dir):
        if folder.exists():
            shutil.rmtree(folder)
    if spec_file.exists():
        spec_file.unlink()
    if release_zip_path.exists():
        release_zip_path.unlink()

    print(f"[4/7] Запуск PyInstaller для {ENTRY_SCRIPT} (v{version})...")
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconsole",
        "--onefile",
    ]
    for pkg in COLLECT_ALL_PACKAGES:
        cmd.extend(["--collect-all", pkg])
    for mod in HIDDEN_IMPORTS:
        cmd.extend(["--hidden-import", mod])

    cmd.extend([
        "--icon",
        str(icon_path),
        "--add-data",
        f"{icon_path};.",
        "--add-data",
        f"{toml_path};.",
        "--name",
        APP_NAME,
        str(project_dir / ENTRY_SCRIPT),
    ])

    result = subprocess.run(cmd, cwd=project_dir)
    if result.returncode != 0:
        print("[ОШИБКА] Сборка PyInstaller завершилась с ошибкой!")
        sys.exit(result.returncode)

    exe_source = dist_dir / f"{APP_NAME}.exe"
    if not exe_source.exists():
        print(f"[ОШИБКА] Не найден собранный файл: {exe_source}")
        sys.exit(1)

    print(f"[5/7] Упаковка релиза в {release_package_dir}...")
    release_package_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(exe_source, release_package_dir / f"{APP_NAME}.exe")

    for extra_name in RELEASE_EXTRA_FILES:
        src_extra = project_dir / extra_name
        if src_extra.exists():
            shutil.copy2(src_extra, release_package_dir / extra_name)
            print(f" -> Включён файл релиза: {extra_name}")

    print("[6/7] Удаление временных файлов сборки...")
    shutil.rmtree(dist_dir, ignore_errors=True)
    shutil.rmtree(build_dir, ignore_errors=True)
    if spec_file.exists():
        spec_file.unlink()

    print(f"[7/7] Создание релизного архива {release_zip_path.name}...")
    create_release_zip(release_package_dir, release_zip_path)
    zip_size_mb = release_zip_path.stat().st_size / (1024 * 1024)

    print("\n" + "=" * 55)
    print(f"[ГОТОВО] VibeCode Helper v{version} успешно собран:")
    print(f" -> Папка: {release_package_dir}")
    print(f" -> Архив: {release_zip_path} ({zip_size_mb:.1f} МБ)")
    print(f"Просто распакуй '{APP_NAME}' в корень любого проекта!")
    print("=" * 55)


if __name__ == "__main__":
    build()
