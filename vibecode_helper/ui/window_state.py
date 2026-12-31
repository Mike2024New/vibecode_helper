import json
import re
import customtkinter as ctk
from loguru import logger

from ..clipboard_files import cleanup_copies_dir
from ..config import (
    DEFAULT_CORRUPT_MARKERS,
    DEFAULT_GLOBAL_EXCLUDES,
    DEFAULT_PRESETS,
    DEFAULT_TAG_PREFIX,
    FALLBACK_VERSION,
    build_default_prompts,
    build_system_prompt_text,
    sanitize_tag_prefix,
)
from .hotkey_bindings import HotkeysBindingMixin
from .hotkeys_dialog import DEFAULT_HOTKEYS


class WindowStateMixin(HotkeysBindingMixin):
    """Управление конфигурацией (presets.json), геометрией окна и горячими клавишами."""

    def _merge_hotkeys_with_defaults(self, loaded_hk) -> dict[str, str]:
        merged = dict(DEFAULT_HOTKEYS)
        if isinstance(loaded_hk, dict):
            for k, v in loaded_hk.items():
                if k in merged and isinstance(v, str):
                    merged[k] = v
        return merged

    def _ensure_system_prompts(self, loaded_prompts: list[dict]) -> list[dict]:
        """Гарантирует наличие системных промптов и актуальность их текста с текущим tag_prefix."""
        result = [dict(p) for p in loaded_prompts]
        prefix = sanitize_tag_prefix(getattr(self, "tag_prefix", DEFAULT_TAG_PREFIX))
        default_prompts = build_default_prompts(prefix)
        sys_defaults = {item["id"]: item for item in default_prompts}

        for item in result:
            pid = item.get("id")
            if pid in sys_defaults:
                default_item = sys_defaults[pid]
                item["name"] = default_item["name"]
                item["text"] = build_system_prompt_text(prefix)
                item["is_system"] = True

        existing_ids = {p.get("id") for p in result if p.get("id")}
        for sys_item in reversed(default_prompts):
            if sys_item["id"] not in existing_ids:
                result.insert(0, dict(sys_item))
        return result

    def _serialize_config_payload(self) -> str:
        data = {
            "app_version": getattr(self, "app_version", FALLBACK_VERSION),
            "tag_prefix": sanitize_tag_prefix(getattr(self, "tag_prefix", DEFAULT_TAG_PREFIX)),
            "presets": self.presets,
            "preset_groups": getattr(self, "preset_groups", []),
            "test_profiles": getattr(self, "test_profiles", []),
            "active_test_profile": getattr(self, "active_test_profile", ""),
            "scripts": getattr(self, "scripts", []),
            "global_excludes": self.global_excludes,
            "corrupt_markers": getattr(
                self, "corrupt_markers", list(DEFAULT_CORRUPT_MARKERS)
            ),
            "prompts": self.prompts,
            "include_prompts_in_context": getattr(
                self, "include_prompts_in_context", True
            ),
            "cursor_toast_enabled": bool(getattr(self, "cursor_toast_enabled", True)),
            "cursor_toast_seconds": float(getattr(self, "cursor_toast_seconds", 4.0)),
            "stt_model": getattr(self, "stt_model", "gigaam-v3-e2e-ctc"),
            "stt_prefer_int8": bool(getattr(self, "stt_prefer_int8", True)),
            "hotkeys": getattr(self, "hotkeys", dict(DEFAULT_HOTKEYS)),
            "appearance_mode": self.appearance_mode,
            "history_limit": self.history_limit,
            "marker_search_lines": self.marker_search_lines,
            "font_family": getattr(self, "font_family", "Consolas"),
            "font_size": getattr(self, "font_size", 15),
            "window_geometry": self.window_geometry,
        }
        return json.dumps(data, ensure_ascii=False, indent=2)

    def load_presets_config(self):
        self._last_saved_config_json: str | None = None
        if self.presets_file.exists():
            try:
                raw_text = self.presets_file.read_text(encoding="utf-8")
                data = json.loads(raw_text)
                self.tag_prefix = sanitize_tag_prefix(data.get("tag_prefix", DEFAULT_TAG_PREFIX))
                self.presets = data.get("presets", DEFAULT_PRESETS)
                raw_groups = data.get("preset_groups", [])
                self.preset_groups = (
                    [dict(g) for g in raw_groups if isinstance(g, dict) and g.get("name")]
                    if isinstance(raw_groups, list)
                    else []
                )
                raw_test_profiles = data.get("test_profiles", [])
                self.test_profiles = (
                    [dict(tp) for tp in raw_test_profiles if isinstance(tp, dict) and tp.get("name")]
                    if isinstance(raw_test_profiles, list)
                    else []
                )
                self.active_test_profile = str(data.get("active_test_profile", ""))
                raw_scripts = data.get("scripts", [])
                self.scripts = (
                    [dict(s) for s in raw_scripts if isinstance(s, dict) and s.get("name")]
                    if isinstance(raw_scripts, list)
                    else []
                )
                self.global_excludes = data.get("global_excludes", DEFAULT_GLOBAL_EXCLUDES)
                self.corrupt_markers = list(
                    data.get("corrupt_markers", DEFAULT_CORRUPT_MARKERS)
                )
                self.prompts = self._ensure_system_prompts(data.get("prompts", []))
                self.include_prompts_in_context = bool(
                    data.get("include_prompts_in_context", True)
                )
                self.cursor_toast_enabled = bool(
                    data.get("cursor_toast_enabled", True)
                )
                self.cursor_toast_seconds = max(
                    1.0, min(15.0, float(data.get("cursor_toast_seconds", 4.0)))
                )
                self.stt_model = str(data.get("stt_model", "gigaam-v3-e2e-ctc"))
                self.stt_prefer_int8 = bool(data.get("stt_prefer_int8", True))
                self.hotkeys = self._merge_hotkeys_with_defaults(data.get("hotkeys"))
                self.appearance_mode = data.get("appearance_mode", "dark")
                self.history_limit = int(data.get("history_limit", 10))
                self.marker_search_lines = int(data.get("marker_search_lines", 20))
                self.font_family = str(data.get("font_family", "Consolas"))
                self.font_size = int(data.get("font_size", 15))
                self.window_geometry = data.get("window_geometry")
                ctk.set_appearance_mode(self.appearance_mode)

                normalized_json = self._serialize_config_payload()
                if normalized_json == raw_text:
                    self._last_saved_config_json = raw_text
                else:
                    self.save_presets_config(force=True)
                return
            except Exception:
                pass
        self.tag_prefix = DEFAULT_TAG_PREFIX
        self.presets = [dict(p) for p in DEFAULT_PRESETS]
        self.preset_groups = []
        self.test_profiles = []
        self.active_test_profile = ""
        self.scripts = []
        self.global_excludes = list(DEFAULT_GLOBAL_EXCLUDES)
        self.corrupt_markers = list(DEFAULT_CORRUPT_MARKERS)
        self.prompts = build_default_prompts(self.tag_prefix)
        self.include_prompts_in_context = True
        self.cursor_toast_enabled = True
        self.cursor_toast_seconds = 4.0
        self.stt_model = "gigaam-v3-e2e-ctc"
        self.stt_prefer_int8 = True
        self.hotkeys = dict(DEFAULT_HOTKEYS)
        self.save_presets_config(force=True)

    def save_presets_config(self, force: bool = False):
        try:
            serialized = self._serialize_config_payload()
            if not force and serialized == getattr(self, "_last_saved_config_json", None):
                return
            self.presets_file.write_text(serialized, encoding="utf-8")
            self._last_saved_config_json = serialized
        except Exception as e:
            logger.error(f"Не удалось сохранить presets.json: {e}")

    def apply_saved_geometry(self):
        """Восстанавливает сохранённые размеры и позицию окна с проверкой границ экрана."""
        default_geom = "820x460"
        if not self.window_geometry:
            self.geometry(default_geom)
            return

        match = re.match(r"^(\d+)x(\d+)\+(-?\d+)\+(-?\d+)$", self.window_geometry)
        if not match:
            self.geometry(default_geom)
            return

        w, h, x, y = map(int, match.groups())
        w = max(720, w)
        h = max(400, h)

        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        if x < -w + 80 or x > screen_w - 80:
            x = 100
        if y < 0 or y > screen_h - 80:
            y = 100

        self.geometry(f"{w}x{h}+{x}+{y}")

    def on_closing(self):
        """Останавливает запись STT, сохраняет геометрию окна и удаляет папку copies/."""
        self._is_closing = True
        if hasattr(self, "_stats_generation"):
            self._stats_generation += 1

        try:
            if hasattr(self, "stt_engine") and self.stt_engine.is_recording:
                self.stt_engine.stop_recording_and_get_audio()
            cleanup_copies_dir(self.app_dir)
            if getattr(self, "is_compact_mode", False):
                if getattr(self, "_full_geometry_backup", None):
                    self.window_geometry = self._full_geometry_backup
                self.save_presets_config()
            elif self.state() == "normal":
                self.window_geometry = self.geometry()
                self.save_presets_config()
            logger.info(f"Завершение сессии. Сохранена геометрия окна: {self.window_geometry}")
        except Exception as e:
            logger.warning(f"Не удалось сохранить геометрию при закрытии: {e}")
        finally:
            self.destroy()
