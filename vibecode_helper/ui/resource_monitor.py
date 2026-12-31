import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import sys
import time
import threading

if sys.platform == "win32":
    class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    class _FILETIME(ctypes.Structure):
        _fields_ = [
            ("dwLowDateTime", wintypes.DWORD),
            ("dwHighDateTime", wintypes.DWORD),
        ]

    def _filetime_to_seconds(ft: _FILETIME) -> float:
        ticks = (ft.dwHighDateTime << 32) | ft.dwLowDateTime
        return ticks / 10_000_000.0


def get_process_ram_mb() -> float:
    """Возвращает текущее потребление RAM процессом (Working Set) в мегабайтах."""
    if sys.platform == "win32":
        try:
            counters = _PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
            kernel32 = ctypes.windll.kernel32
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            h_proc = kernel32.GetCurrentProcess()

            mem_fn = getattr(kernel32, "K32GetProcessMemoryInfo", None)
            if mem_fn is None:
                mem_fn = ctypes.windll.psapi.GetProcessMemoryInfo

            mem_fn.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
                wintypes.DWORD,
            ]
            mem_fn.restype = wintypes.BOOL

            if mem_fn(h_proc, ctypes.byref(counters), counters.cb):
                return counters.WorkingSetSize / (1024 * 1024)
        except Exception:
            pass
    try:
        import resource  # type: ignore

        rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return rss_kb / (1024 * 1024) if sys.platform == "darwin" else rss_kb / 1024.0
    except Exception:
        return 0.0


def get_process_cpu_seconds() -> float:
    """Возвращает суммарное процессорное время текущего процесса в секундах."""
    if sys.platform == "win32":
        try:
            creation = _FILETIME()
            exit_t = _FILETIME()
            kernel_t = _FILETIME()
            user_t = _FILETIME()
            kernel32 = ctypes.windll.kernel32
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            kernel32.GetProcessTimes.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(_FILETIME),
                ctypes.POINTER(_FILETIME),
                ctypes.POINTER(_FILETIME),
                ctypes.POINTER(_FILETIME),
            ]
            kernel32.GetProcessTimes.restype = wintypes.BOOL
            h_proc = kernel32.GetCurrentProcess()
            if kernel32.GetProcessTimes(
                h_proc,
                ctypes.byref(creation),
                ctypes.byref(exit_t),
                ctypes.byref(kernel_t),
                ctypes.byref(user_t),
            ):
                return _filetime_to_seconds(kernel_t) + _filetime_to_seconds(user_t)
        except Exception:
            pass
    return time.process_time()


def _dir_size_bytes(folder: Path) -> int:
    if not folder.exists() or not folder.is_dir():
        return 0
    total = 0
    try:
        for root, _dirs, files in os.walk(folder):
            for fname in files:
                try:
                    total += (Path(root) / fname).stat().st_size
                except OSError:
                    pass
    except OSError:
        pass
    return total


def estimate_history_buffer_bytes(history_manager) -> int:
    """Оценивает объём снимков файлов в стеке отката в памяти."""
    if history_manager is None:
        return 0
    total = 0
    for entry in getattr(history_manager, "entries", []):
        if getattr(entry, "old_bytes", None):
            total += len(entry.old_bytes)
        for item in getattr(entry, "batch_items", []):
            if getattr(item, "old_bytes", None):
                total += len(item.old_bytes)
    return total


def format_size_compact(num_bytes: int) -> str:
    if num_bytes < 1024 * 1024:
        return f"{max(0.0, num_bytes / 1024):.0f} КБ"
    if num_bytes < 1024 * 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.1f} МБ"
    return f"{num_bytes / (1024 * 1024 * 1024):.2f} ГБ"


class AppResourceMonitor:
    """Периодически замеряет CPU, RAM, место на SSD и вес истории / STT-модели."""

    def __init__(self, app):
        self.app = app
        self._last_wall = time.monotonic()
        self._last_cpu = get_process_cpu_seconds()
        self._cpu_cores = max(1, os.cpu_count() or 1)
        self._cached_disk_bytes = 0
        self._last_disk_scan = 0.0
        self._worker_busy = False

    def collect_status_text(self) -> str:
        now_wall = time.monotonic()
        now_cpu = get_process_cpu_seconds()
        dt_wall = max(0.05, now_wall - self._last_wall)
        dt_cpu = max(0.0, now_cpu - self._last_cpu)
        self._last_wall = now_wall
        self._last_cpu = now_cpu

        cpu_pct = min(100.0, (dt_cpu / dt_wall / self._cpu_cores) * 100.0)
        ram_mb = get_process_ram_mb()

        # Сканируем диск раз в 10 секунд, чтобы не нагружать файловую систему
        if now_wall - self._last_disk_scan >= 10.0 or self._last_disk_scan == 0.0:
            app_dir = getattr(self.app, "app_dir", None)
            if app_dir is not None:
                base = Path(app_dir)
                disk_bytes = (
                    _dir_size_bytes(base / "logs")
                    + _dir_size_bytes(base / "models")
                )
                presets_p = base / "presets.json"
                if presets_p.exists():
                    try:
                        disk_bytes += presets_p.stat().st_size
                    except OSError:
                        pass
                self._cached_disk_bytes = disk_bytes
            self._last_disk_scan = now_wall

        hist = getattr(self.app, "history", None)
        hist_count = len(getattr(hist, "entries", []))
        hist_limit = getattr(hist, "max_items", getattr(self.app, "history_limit", 10))
        hist_bytes = estimate_history_buffer_bytes(hist)

        stt_engine = getattr(self.app, "_stt_engine", None)
        stt_loaded = bool(
            stt_engine is not None and getattr(stt_engine, "_recognizer", None) is not None
        )
        stt_badge = (
            f"🎙 STT в RAM ({getattr(self.app, 'stt_model', 'gigaam')})"
            if stt_loaded
            else "🎙 STT: не в RAM"
        )

        return (
            f"⚡ CPU: {cpu_pct:.1f}%   |   "
            f"🧠 RAM: {ram_mb:.1f} МБ ({stt_badge})   |   "
            f"💾 SSD (logs/models): {format_size_compact(self._cached_disk_bytes)}   |   "
            f"↩ История: {hist_count}/{hist_limit} ({format_size_compact(hist_bytes)})"
        )

    def refresh_async(self):
        if self._worker_busy or getattr(self.app, "_is_closing", False):
            return
        self._worker_busy = True

        def _worker():
            try:
                text = self.collect_status_text()
            except Exception:
                text = ""
            finally:
                self._worker_busy = False

            if not text or getattr(self.app, "_is_closing", False):
                return
            try:
                self.app.after(0, lambda t=text: self._apply_text(t))
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()

    def _apply_text(self, text: str):
        if getattr(self.app, "_is_closing", False):
            return
        lbl = getattr(self.app, "resource_status_label", None)
        if lbl is not None and lbl.winfo_exists():
            lbl.configure(text=text)
