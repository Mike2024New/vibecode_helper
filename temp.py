import hashlib
import os
import sys


def file_hash(path, algorithm="sha256", chunk_size=65536):
    """Считает хеш файла, читая его частями (чтобы не грузить большие файлы в память)."""
    h = hashlib.new(algorithm)
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def main(folder, algorithm="sha256"):
    for root, dirs, files in os.walk(folder):
        for name in files:
            full_path = os.path.join(root, name)
            try:
                digest = file_hash(full_path, algorithm)
            except (PermissionError, OSError) as e:
                print(f"{name} : ОШИБКА ({e})", file=sys.stderr)
                continue
            # Если файлы лежат во вложенных папках, можно выводить относительный путь:
            rel_path = os.path.relpath(full_path, folder)
            print(f"{rel_path} : {digest}")


if __name__ == "__main__":
    folder = r"S:\_projects\python_new\copy_chat\models"
    main(folder, algorithm="sha256")