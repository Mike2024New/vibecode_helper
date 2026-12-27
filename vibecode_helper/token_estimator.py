import re

_NON_CYRILLIC_RE = re.compile(r"[^а-яА-ЯёЁ]+")


def estimate_tokens_smart(text: str) -> tuple[int, int, int]:
    """Оценивает количество токенов без аллокации списков символов в памяти."""
    if not text:
        return 0, 0, 0

    total_len = len(text)
    cyrillic_chars = len(_NON_CYRILLIC_RE.sub("", text))
    other_chars = total_len - cyrillic_chars

    tokens = int(round((cyrillic_chars / 2.1) + (other_chars / 3.8)))
    return max(1, tokens), cyrillic_chars, other_chars


def format_number_spaced(value: int) -> str:
    """Форматирует целое число с разделителем тысяч в виде пробела."""
    return f"{value:,}".replace(",", " ")


def format_bytes_human(num_bytes: int) -> str:
    """Переводит размер в байтах в читаемый вид (Б, КБ, МБ)."""
    if num_bytes < 1024:
        return f"{num_bytes} Б"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} КБ"
    return f"{num_bytes / (1024 * 1024):.2f} МБ"
