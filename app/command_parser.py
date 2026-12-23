"""Parse a small, explicit subset of Persian drawing commands.

This parser only creates previewable operations. It does not execute AutoCAD commands.
"""
from __future__ import annotations

import math
import re
from typing import Any

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


class CommandError(ValueError):
    """Raised when a user command is not in the supported MVP syntax."""


def _numbers(text: str) -> list[float]:
    normalized = text.translate(_DIGITS).replace("٫", ".").replace("،", ",")
    tokens = re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?", normalized)
    values = [float(token) for token in tokens]
    if not all(math.isfinite(value) and abs(value) <= 1_000_000 for value in values):
        raise CommandError("مختصات باید عددی و در محدوده مجاز باشند.")
    return values


def parse_command(text: str) -> dict[str, Any]:
    """Convert supported Persian text to a validated operation dictionary."""
    raw = text.strip()
    if not raw:
        raise CommandError("لطفاً یک دستور وارد کنید.")

    normalized = raw.translate(_DIGITS).replace("،", ",").replace("٫", ".")
    values = _numbers(normalized)

    if "خط" in raw:
        if len(values) != 4:
            raise CommandError("برای خط، چهار عدد وارد کنید: خط 0,0 تا 100,0")
        return {"action": "draw_line", "start": values[:2], "end": values[2:4]}

    if "مستطیل" in raw:
        if len(values) != 4:
            raise CommandError("برای مستطیل، چهار عدد گوشه اول و دوم را وارد کنید.")
        x1, y1, x2, y2 = values
        if x1 == x2 or y1 == y2:
            raise CommandError("طول و عرض مستطیل نباید صفر باشد.")
        return {"action": "draw_rectangle", "first_corner": [x1, y1], "opposite_corner": [x2, y2]}

    if "دایره" in raw:
        if len(values) != 3:
            raise CommandError("برای دایره، سه عدد وارد کنید: دایره 50,50 شعاع 20")
        x, y, radius = values
        if radius <= 0:
            raise CommandError("شعاع دایره باید بزرگ‌تر از صفر باشد.")
        return {"action": "draw_circle", "center": [x, y], "radius": radius}

    raise CommandError("فعلاً فقط دستورهای خط، مستطیل و دایره پشتیبانی می‌شوند.")


def describe_operation(operation: dict[str, Any]) -> str:
    """Return a readable Persian preview."""
    action = operation["action"]
    if action == "draw_line":
        return f"ترسیم خط از {operation['start']} تا {operation['end']}"
    if action == "draw_rectangle":
        return f"ترسیم مستطیل از {operation['first_corner']} تا {operation['opposite_corner']}"
    if action == "draw_circle":
        return f"ترسیم دایره با مرکز {operation['center']} و شعاع {operation['radius']}"
    raise CommandError("نوع عملیات ناشناخته است.")
