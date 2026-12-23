from __future__ import annotations

import sys

from app.commands import DrawingOperation, parse_persian_command

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QPlainTextEdit, QVBoxLayout, QWidget
)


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
        # Always parse the current text again: never execute a stale preview.
        try:
            operation = parse_persian_command(self.command_input.toPlainText().strip())
        except Exception as exc:
            self.operation = None
            self.execute_button.setEnabled(False)
            self.status.setPlainText(f"دستور فعلی معتبر نیست و اجرا نشد: {exc}")
            return

        self.operation = operation
        try:
            _app, doc = get_active_autocad_document()
        except Exception as exc:
            self.status.setPlainText(str(exc))
            self.execute_button.setEnabled(False)
            return

        answer = QMessageBox.question(
            self,
            "تأیید ترسیم",
            f"این عملیات در نقشه فعال زیر اجرا شود؟\n\n{doc.Name}\n\n"
            f"{operation.description}\n\n"
            "قبل از تأیید، مطمئن شوید همین نقشه آزمایشی فعال است.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            self.status.setPlainText("اجرا به درخواست کاربر لغو شد.")
            return

        try:
            # The command is generated only by the restricted geometry parser.
            doc.SendCommand(operation.autocad_command())
            self.status.setPlainText(
                f"فرمان به نقشه «{doc.Name}» ارسال شد.\n"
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
