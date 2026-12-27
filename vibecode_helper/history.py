from dataclasses import dataclass
from datetime import datetime
from loguru import logger

from .file_ops import delete_file_and_cleanup, resolve_safe_target


@dataclass
class HistoryEntry:
    entry_id: str
    timestamp: str
    action_type: str  # "CREATED" | "UPDATED" | "DELETED"
    project_root: str
    rel_path: str
    old_bytes: bytes | None  # None, если файл был создан с нуля
    summary: str
    reverted: bool = False


class HistoryManager:
    """Хранит последние N операций с файлами в оперативной памяти для мгновенного отката."""

    def __init__(self, max_items: int = 10):
        self.max_items = max(1, max_items)
        self.entries: list[HistoryEntry] = []

    def clear(self):
        self.entries.clear()

    def set_limit(self, new_limit: int):
        self.max_items = max(1, new_limit)
        if len(self.entries) > self.max_items:
            self.entries = self.entries[: self.max_items]

    def record(
        self,
        action_type: str,
        project_root: str,
        rel_path: str,
        old_bytes: bytes | None,
        summary: str,
    ) -> HistoryEntry:
        entry = HistoryEntry(
            entry_id=f"{datetime.now().strftime('%H%M%S%f')}",
            timestamp=datetime.now().strftime("%H:%M:%S"),
            action_type=action_type,
            project_root=project_root,
            rel_path=rel_path,
            old_bytes=old_bytes,
            summary=summary,
        )
        self.entries.insert(0, entry)
        if len(self.entries) > self.max_items:
            self.entries = self.entries[: self.max_items]
        return entry

    def revert(self, entry: HistoryEntry) -> tuple[bool, str]:
        if entry.reverted:
            return False, f"[WARN] Действие для {entry.rel_path} уже было откачено."

        target_file = resolve_safe_target(entry.project_root, entry.rel_path)
        if not target_file:
            return False, f"[ОШИБКА] Небезопасный путь при откате: {entry.rel_path}"

        try:
            # 1. Откат создания нового файла -> удаляем его
            if entry.action_type == "CREATED":
                if target_file.exists():
                    ok, msg, _ = delete_file_and_cleanup(
                        entry.project_root, target_file, entry.rel_path
                    )
                    if not ok:
                        return False, msg
                entry.reverted = True
                logger.info(f"REVERTED_CREATE | {entry.rel_path}")
                return True, f"[ОТКАТ] Удалён созданный файл: {entry.rel_path}"

            # 2. Откат обновления или удаления -> восстанавливаем исходные байты
            if entry.old_bytes is not None:
                target_file.parent.mkdir(parents=True, exist_ok=True)
                target_file.write_bytes(entry.old_bytes)
                entry.reverted = True

                if entry.action_type == "DELETED":
                    logger.info(f"REVERTED_DELETE | {entry.rel_path}")
                    return True, f"[ОТКАТ] Восстановлен удалённый файл: {entry.rel_path}"
                else:
                    logger.info(f"REVERTED_UPDATE | {entry.rel_path}")
                    return True, f"[ОТКАТ] Возвращена предыдущая версия: {entry.rel_path}"

            return False, f"[ОШИБКА] Нет сохранённого снимка для {entry.rel_path}"

        except Exception as e:
            logger.exception(f"Ошибка при откате {entry.rel_path}: {e}")
            return False, f"[ОШИБКА] Сбой при откате {entry.rel_path}: {e}"
