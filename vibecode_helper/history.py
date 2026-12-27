from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger

from .file_ops import delete_file_and_cleanup, resolve_safe_target


@dataclass
class BatchItemSnapshot:
    action_type: str  # "CREATED" | "UPDATED"
    rel_path: str
    old_bytes: bytes | None


@dataclass
class HistoryEntry:
    entry_id: str
    timestamp: str
    action_type: str  # "CREATED" | "UPDATED" | "DELETED" | "BATCH"
    project_root: str
    rel_path: str
    old_bytes: bytes | None  # None, если файл был создан с нуля
    summary: str
    reverted: bool = False
    batch_items: list[BatchItemSnapshot] = field(default_factory=list)


class HistoryManager:
    """Хранит последние N операций (одиночных и пакетных) для мгновенного отката."""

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
        self._push(entry)
        return entry

    def record_batch(
        self,
        project_root: str,
        items: list[BatchItemSnapshot],
        summary: str,
    ) -> HistoryEntry:
        label = f"Пакет: {len(items)} ф."
        entry = HistoryEntry(
            entry_id=f"{datetime.now().strftime('%H%M%S%f')}",
            timestamp=datetime.now().strftime("%H:%M:%S"),
            action_type="BATCH",
            project_root=project_root,
            rel_path=label,
            old_bytes=None,
            summary=summary,
            batch_items=list(items),
        )
        self._push(entry)
        return entry

    def _push(self, entry: HistoryEntry):
        self.entries.insert(0, entry)
        if len(self.entries) > self.max_items:
            self.entries = self.entries[: self.max_items]

    def _revert_single_operation(
        self, project_root: str, action_type: str, rel_path: str, old_bytes: bytes | None
    ) -> tuple[bool, str]:
        target_file = resolve_safe_target(project_root, rel_path)
        if not target_file:
            return False, f"[ОШИБКА] Небезопасный путь при откате: {rel_path}"

        if action_type == "CREATED":
            if target_file.exists():
                ok, msg, _ = delete_file_and_cleanup(project_root, target_file, rel_path)
                if not ok:
                    return False, msg
            logger.info(f"REVERTED_CREATE | {rel_path}")
            return True, f"[ОТКАТ] Удалён созданный файл: {rel_path}"

        if old_bytes is not None:
            target_file.parent.mkdir(parents=True, exist_ok=True)
            target_file.write_bytes(old_bytes)
            if action_type == "DELETED":
                logger.info(f"REVERTED_DELETE | {rel_path}")
                return True, f"[ОТКАТ] Восстановлен удалённый файл: {rel_path}"
            logger.info(f"REVERTED_UPDATE | {rel_path}")
            return True, f"[ОТКАТ] Возвращена предыдущая версия: {rel_path}"

        return False, f"[ОШИБКА] Нет сохранённого снимка для {rel_path}"

    def revert(self, entry: HistoryEntry) -> tuple[bool, str]:
        if entry.reverted:
            return False, f"[WARN] Действие для {entry.rel_path} уже было откачено."

        try:
            if entry.action_type == "BATCH":
                if not entry.batch_items:
                    return False, "[ОШИБКА] Пакет пуст, нечего откатывать."

                reverted_lines: list[str] = []
                errors: list[str] = []
                for item in reversed(entry.batch_items):
                    ok, msg = self._revert_single_operation(
                        entry.project_root, item.action_type, item.rel_path, item.old_bytes
                    )
                    if ok:
                        reverted_lines.append(f"  • {msg}")
                    else:
                        errors.append(f"  • {msg}")

                entry.reverted = True
                logger.info(
                    f"REVERTED_BATCH | total={len(entry.batch_items)} | ok={len(reverted_lines)} | err={len(errors)}"
                )
                header = f"[ОТКАТ ПАКЕТА 📦] Восстановлено файлов: {len(reverted_lines)} из {len(entry.batch_items)}"
                details = "\n".join(reverted_lines + errors)
                return True, f"{header}\n{details}" if details else header

            ok, msg = self._revert_single_operation(
                entry.project_root, entry.action_type, entry.rel_path, entry.old_bytes
            )
            if ok:
                entry.reverted = True
            return ok, msg

        except Exception as e:
            logger.exception(f"Ошибка при откате {entry.rel_path}: {e}")
            return False, f"[ОШИБКА] Сбой при откате {entry.rel_path}: {e}"
