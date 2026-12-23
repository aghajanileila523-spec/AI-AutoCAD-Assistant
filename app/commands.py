from __future__ import annotations

import math
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class DrawingOperation:
    kind: str
    values: tuple[float, ...]
    description: str
    text: str = ""

    def autocad_command(self) -> str:
        def point(x: float, y: float) -> str:
            return f"{x:.6f},{y:.6f}"

        if self.kind == "line":
            x1, y1, x2, y2 = self.values
            return f"_.LINE\n{point(x1, y1)}\n{point(x2, y2)}\n\n"
        if self.kind == "rectangle":
            x1, y1, x2, y2 = self.values
            return f"_.RECTANG\n{point(x1, y1)}\n{point(x2, y2)}\n"
        if self.kind == "circle":
            x, y, radius = self.values
            return f"_.CIRCLE\n{point(x, y)}\n{radius:.6f}\n"
        if self.kind == "layer":
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", self.text):
                raise ValueError("نام لایه نامعتبر است.")
            return f"_.-LAYER\\n_M\\n{self.text}\\n\\n"
        if self.kind == "dimension":
            x1, y1, x2, y2, dx, dy = self.values
            return (
                f"_.DIMLINEAR\n{point(x1, y1)}\n{point(x2, y2)}\n"
                f"{point(dx, dy)}\n"
            )
        if self.kind == "arc":
            x1, y1, x2, y2, x3, y3 = self.values
            return (
                f"_.ARC\n{point(x1, y1)}\n{point(x2, y2)}\n"
                f"{point(x3, y3)}\n"
            )
        if self.kind == "polyline":
            points = [point(self.values[i], self.values[i + 1])
                      for i in range(0, len(self.values), 2)]
            return "_.PLINE\n" + "\n".join(points) + "\n\n"
        raise ValueError("عملیات پشتیبانی‌نشده است.")


DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def parse_persian_command(text: str) -> DrawingOperation:
    normalized = text.translate(DIGIT_MAP).replace("٫", ".")
    numbers = [float(item) for item in re.findall(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)", normalized)]
    if not all(math.isfinite(value) and abs(value) <= 1_000_000 for value in numbers):
        raise ValueError("مختصات باید عددی محدود و حداکثر در بازهٔ یک میلیون باشند.")

    layer_match = re.fullmatch(
        r"\\s*(?:لایه|layer)\\s+(?:بساز|ایجاد\\s+کن|create)\\s+([A-Za-z][A-Za-z0-9_-]{0,31})\\s*",
        normalized,
        re.IGNORECASE,
    )
    if layer_match:
        name = layer_match.group(1)
        return DrawingOperation("layer", (), f"ساخت و فعال‌کردن لایهٔ {name}", text=name)

    if re.search(r"اندازه.?گذار|dimension|dimlinear", normalized, re.IGNORECASE):
        if len(numbers) != 6:
            raise ValueError("نمونه: اندازه‌گذاری از 0,0 تا 100,0 در 50,20")
        x1, y1, x2, y2, dx, dy = numbers
        if x1 == x2 and y1 == y2:
            raise ValueError("دو نقطهٔ اندازه‌گذاری نباید یکسان باشند.")
        return DrawingOperation(
            "dimension", tuple(numbers),
            f"اندازه‌گذاری از ({x1}, {y1}) تا ({x2}, {y2}) با محل نمایش ({dx}, {dy})"
        )

    if re.search(r"قوس|arc", normalized, re.IGNORECASE):
        if len(numbers) != 6:
            raise ValueError("نمونه: قوس از 0,0 از 50,50 تا 100,0")
        x1, y1, x2, y2, x3, y3 = numbers
        cross = (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1)
        if abs(cross) < 1e-9:
            raise ValueError("سه نقطهٔ قوس نباید روی یک خط باشند.")
        return DrawingOperation(
            "arc", tuple(numbers),
            f"قوس از ({x1}, {y1}) از ({x2}, {y2}) تا ({x3}, {y3})"
        )

    if re.search(r"چندخطی|polyline", normalized, re.IGNORECASE):
        if len(numbers) < 4 or len(numbers) % 2:
            raise ValueError("نمونه: چندخطی از 0,0 تا 50,0 تا 50,50")
        points = list(zip(numbers[::2], numbers[1::2]))
        if any(points[i] == points[i - 1] for i in range(1, len(points))):
            raise ValueError("دو نقطهٔ متوالی چندخطی نباید یکسان باشند.")
        description = "چندخطی با نقاط " + "، ".join(f"({x}, {y})" for x, y in points)
        return DrawingOperation("polyline", tuple(numbers), description)

    if re.search(r"دایره|circle", normalized, re.IGNORECASE):
        if len(numbers) != 3:
            raise ValueError("نمونه: دایره مرکز 50,50 شعاع 20")
        x, y, radius = numbers
        if radius <= 0:
            raise ValueError("شعاع دایره باید بزرگ‌تر از صفر باشد.")
        return DrawingOperation("circle", (x, y, radius), f"دایره با مرکز ({x}, {y}) و شعاع {radius}")

    if re.search(r"مستطیل|چهارگوش|rectangle", normalized, re.IGNORECASE):
        if len(numbers) != 4:
            raise ValueError("نمونه: مستطیل از 0,0 تا 100,50")
        x1, y1, x2, y2 = numbers
        if x1 == x2 or y1 == y2:
            raise ValueError("عرض و ارتفاع مستطیل نباید صفر باشند.")
        return DrawingOperation("rectangle", (x1, y1, x2, y2), f"مستطیل از ({x1}, {y1}) تا ({x2}, {y2})")

    if re.search(r"خط|لاین|line", normalized, re.IGNORECASE):
        if len(numbers) != 4:
            raise ValueError("نمونه: خط از 0,0 تا 100,0")
        x1, y1, x2, y2 = numbers
        if x1 == x2 and y1 == y2:
            raise ValueError("ابتدا و انتهای خط نباید یکسان باشند.")
        return DrawingOperation("line", (x1, y1, x2, y2), f"خط از ({x1}, {y1}) تا ({x2}, {y2})")

    raise ValueError("فعلاً فقط «خط»، «مستطیل»، «دایره»، «قوس»، «چندخطی» و «اندازه‌گذاری» و «ساخت لایه» پشتیبانی می‌شوند.")


def parse_persian_commands(text: str, max_operations: int = 50) -> list[DrawingOperation]:
    """Parse one drawing operation per non-empty line, preserving input order."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("حداقل یک دستور ترسیمی وارد کنید.")
    if len(lines) > max_operations:
        raise ValueError(f"حداکثر {max_operations} عملیات در هر صف مجاز است.")

    operations = []
    for line_number, line in enumerate(lines, start=1):
        try:
            operations.append(parse_persian_command(line))
        except ValueError as exc:
            raise ValueError(f"خط {line_number}: {exc}") from exc
    return operations
