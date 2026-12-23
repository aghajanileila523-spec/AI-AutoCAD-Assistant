from __future__ import annotations

import math
import re
import sys
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QPlainTextEdit, QVBoxLayout, QWidget
)


@dataclass(frozen=True)
class DrawingOperation:
    kind: str
    values: tuple[float, ...]
    description: str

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
        raise ValueError("عملیات پشتیبانی‌نشده است.")


DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def parse_persian_command(text: str) -> DrawingOperation:
    normalized = text.translate(DIGIT_MAP).replace("٫", ".")
    numbers = [float(item) for item in re.findall(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)", normalized)]
    if not all(math.isfinite(value) and abs(value) <= 1_000_000 for value in numbers):
        raise ValueError("مختصات باید عددی محدود و حداکثر در بازهٔ یک میلیون باشند.")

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

    raise ValueError("فعلاً فقط «خط»، «مستطیل» و «دایره» پشتیبانی می‌شوند.")


def get_active_autocad_document():
    if sys.platform != "win32":
        raise RuntimeError("اتصال مستقیم فقط روی Windows پشتیبانی می‌شود.")
    try:
        import win32com.client
        app = win32com.client.GetActiveObject("AutoCAD.Application")
        return app, app.ActiveDocument
    except Exception as exc:
        raise RuntimeError(
            "AutoCAD باز و آماده نیست. ابتدا AutoCAD 2022 را اجرا و یک نقشه آزمایشی باز کنید."
        ) from exc


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("دستیار فارسی AutoCAD")
        self.resize(680, 500)
        self.operation: DrawingOperation | None = None

        root = QWidget()
        layout = QVBoxLayout(root)
        intro = QLabel(
            "دستور ترسیمی را فارسی بنویسید. در این نسخه، تبدیل دستورها قانون‌محور است "
            "و هنوز از مدل هوش مصنوعی استفاده نمی‌کند."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        layout.addWidget(QLabel("دستور شما:"))
        self.command_input = QPlainTextEdit()
        self.command_input.setPlaceholderText(
            "مثال‌ها:\nخط از 0,0 تا 100,0\nمستطیل از 0,0 تا 100,50\nدایره مرکز 50,50 شعاع 20"
        )
        self.command_input.setMaximumHeight(120)
        layout.addWidget(self.command_input)

        buttons = QHBoxLayout()
        self.preview_button = QPushButton("بررسی و پیش‌نمایش")
        self.preview_button.clicked.connect(self.preview)
        buttons.addWidget(self.preview_button)

        self.connect_button = QPushButton("بررسی اتصال AutoCAD")
        self.connect_button.clicked.connect(self.check_connection)
        buttons.addWidget(self.connect_button)

        self.execute_button = QPushButton("تأیید و ترسیم")
        self.execute_button.setEnabled(False)
        self.execute_button.clicked.connect(self.execute)
        buttons.addWidget(self.execute_button)
        layout.addLayout(buttons)

        self.stop_button = QPushButton("توقف / لغو عملیات بعدی")
        self.stop_button.clicked.connect(self.stop)
        self.stop_button.setEnabled(False)
        layout.addWidget(self.stop_button)

        layout.addWidget(QLabel("وضعیت و پیش‌نمایش:"))
        self.status = QPlainTextEdit()
        self.status.setReadOnly(True)
        layout.addWidget(self.status)

        warning = QLabel(
            "ایمنی: ابتدا یک فایل جدید و آزمایشی مانند AI_TEST.dwg باز کنید. "
            "توقف فقط از ارسال عملیات بعدی جلوگیری می‌کند؛ فرمانی که به AutoCAD ارسال شده "
            "ممکن است قابل لغو فوری نباشد."
        )
        warning.setWordWrap(True)
        warning.setStyleSheet("color: #9a5b00;")
        layout.addWidget(warning)
        self.setCentralWidget(root)

    def preview(self):
        try:
            self.operation = parse_persian_command(self.command_input.toPlainText().strip())
            self.status.setPlainText(
                "عملیات شناسایی شد:\n"
                + self.operation.description
                + "\n\nفرمان محدود و تولیدشده:\n"
                + self.operation.autocad_command()
                + "\n\nبرای اجرا، اتصال AutoCAD را بررسی کنید و سپس «تأیید و ترسیم» را بزنید."
            )
            self.execute_button.setEnabled(True)
            self.stop_button.setEnabled(True)
        except Exception as exc:
            self.operation = None
            self.execute_button.setEnabled(False)
            self.stop_button.setEnabled(False)
            self.status.setPlainText(f"خطا: {exc}")

    def check_connection(self):
        try:
            _app, doc = get_active_autocad_document()
            self.status.setPlainText(f"اتصال برقرار است.\nنقشه فعال: {doc.Name}")
            self.execute_button.setEnabled(self.operation is not None)
        except Exception as exc:
            self.status.setPlainText(str(exc))
            self.execute_button.setEnabled(False)

    def execute(self):
        if self.operation is None:
            self.preview()
            if self.operation is None:
                return
        answer = QMessageBox.question(
            self,
            "تأیید ترسیم",
            f"این عملیات در نقشه فعال اجرا شود؟\n\n{self.operation.description}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            _app, doc = get_active_autocad_document()
            command = self.operation.autocad_command()
            doc.SendCommand(command)
            self.status.setPlainText(
                "فرمان به AutoCAD ارسال شد.\n"
                "نتیجه را در پنجره AutoCAD بررسی کنید. برای عملیات بعدی دوباره پیش‌نمایش بگیرید."
            )
            self.execute_button.setEnabled(False)
            self.stop_button.setEnabled(False)
            self.operation = None
        except Exception as exc:
            self.status.setPlainText(f"ارسال فرمان ناموفق بود: {exc}")

    def stop(self):
        self.operation = None
        self.execute_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.status.setPlainText(
            "عملیات بعدی لغو شد. اگر فرمانی قبلاً به AutoCAD ارسال شده باشد، "
            "این دکمه آن فرمان را از راه دور متوقف نمی‌کند؛ در صورت نیاز در خود AutoCAD کلید Esc را بزنید."
        )


def main():
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
