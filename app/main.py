from __future__ import annotations

import sys

from app.commands import DrawingOperation, parse_persian_commands
from app.autocad import connection_details, document_identity, get_active_autocad_document

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QPlainTextEdit, QVBoxLayout, QWidget
)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("دستیار فارسی AutoCAD")
        self.resize(760, 620)
        self.operations: list[DrawingOperation] = []
        self.next_operation = 0
        self.drawing_name: str | None = None
        self.connection_verified = False
        self.verified_document_identity: str | None = None

        root = QWidget()
        layout = QVBoxLayout(root)
        intro = QLabel(
            "هر دستور را در یک خط بنویسید. برنامه تا ۵۰ عملیات را به ترتیب بررسی می‌کند؛ "
            "هر مرحله جداگانه تأیید می‌شود. تبدیل دستورها در این نسخه قانون‌محور است "
            "و هنوز از مدل هوش مصنوعی استفاده نمی‌کند."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        layout.addWidget(QLabel("دستورهای شما (هر خط یک عملیات):"))
        self.command_input = QPlainTextEdit()
        self.command_input.setPlaceholderText(
            "خط از 0,0 تا 100,0\nمستطیل از 0,0 تا 100,50\n"
            "دایره مرکز 50,50 شعاع 20\nچندخطی از 0,0 تا 50,0 تا 50,50\n"
            "قوس از 0,0 از 50,50 تا 100,0\n"
            "اندازه‌گذاری از 0,0 تا 100,0 در 50,20\n"
            "لایه بساز ARCH_WALLS"
        )
        self.command_input.setMaximumHeight(160)
        self.command_input.textChanged.connect(self.invalidate_preview)
        layout.addWidget(self.command_input)

        buttons = QHBoxLayout()
        self.preview_button = QPushButton("بررسی و پیش‌نمایش صف")
        self.preview_button.clicked.connect(self.preview)
        buttons.addWidget(self.preview_button)

        self.connect_button = QPushButton("بررسی اتصال AutoCAD")
        self.connect_button.clicked.connect(self.check_connection)
        buttons.addWidget(self.connect_button)

        self.execute_button = QPushButton("تأیید و ترسیم مورد بعدی")
        self.execute_button.setEnabled(False)
        self.execute_button.clicked.connect(self.execute_next)
        buttons.addWidget(self.execute_button)
        layout.addLayout(buttons)

        self.stop_button = QPushButton("توقف صف")
        self.stop_button.clicked.connect(self.stop)
        self.stop_button.setEnabled(False)
        layout.addWidget(self.stop_button)

        layout.addWidget(QLabel("وضعیت صف و پیش‌نمایش:"))
        self.status = QPlainTextEdit()
        self.status.setReadOnly(True)
        layout.addWidget(self.status)

        warning = QLabel(
            "ایمنی: فقط روی فایل آزمایشی مانند AI_TEST.dwg اجرا کنید. "
            "نام نقشه هنگام شروع صف ثبت می‌شود و اگر سند فعال عوض شود، ادامه صف متوقف خواهد شد. "
            "توقف صف فرمانی را که قبلاً به AutoCAD ارسال شده تضمینی لغو نمی‌کند؛ "
            "برای قطع فرمان جاری در خود AutoCAD از Esc استفاده کنید."
        )
        warning.setWordWrap(True)
        warning.setStyleSheet("color: #9a5b00;")
        layout.addWidget(warning)
        self.setCentralWidget(root)

    def invalidate_preview(self):
        if self.operations:
            self.operations = []
            self.next_operation = 0
            self.drawing_name = None
            self.connection_verified = False
            self.verified_document_identity = None
            self.execute_button.setEnabled(False)
            self.stop_button.setEnabled(False)
            self.status.setPlainText("متن دستورها تغییر کرد؛ پیش‌نمایش قبلی باطل شد. دوباره صف را بررسی کنید.")

    def preview(self):
        try:
            self.operations = parse_persian_commands(self.command_input.toPlainText())
            self.next_operation = 0
            self.drawing_name = None
            self.connection_verified = False
            self.verified_document_identity = None
            lines = [
                f"{index + 1}. {operation.description}\n"
                f"فرمان AutoCAD: {operation.autocad_command().rstrip()}"
                for index, operation in enumerate(self.operations)
            ]
            self.status.setPlainText(
                f"صف معتبر است: {len(self.operations)} عملیات\n\n"
                + "\n".join(lines)
                + "\n\nبرای شروع، اتصال AutoCAD را بررسی کنید؛ سپس هر بار "
                "«تأیید و ترسیم مورد بعدی» را بزنید."
            )
            self.execute_button.setEnabled(False)
            self.stop_button.setEnabled(True)
        except Exception as exc:
            self.operations = []
            self.next_operation = 0
            self.drawing_name = None
            self.execute_button.setEnabled(False)
            self.stop_button.setEnabled(False)
            self.status.setPlainText(f"خطا در صف: {exc}")

    def check_connection(self):
        try:
            _app, doc = get_active_autocad_document()
            self.connection_verified = True
            self.verified_document_identity = document_identity(doc)
            details = connection_details(_app, doc)
            read_only_note = "\nهشدار: نقشه فقط‌خواندنی است یا وضعیت نوشتن آن قابل تشخیص نیست؛ اجرای عملیات غیرفعال شد." if details["read_only"] else ""
            self.status.setPlainText(
                f"اتصال برقرار است.\nنسخه AutoCAD: {details['version']}\n"
                f"نقشه فعال: {details['name']}\nمسیر: {details['path']}"
                f"{read_only_note}"
            )
            self.execute_button.setEnabled(bool(self.operations) and not details["read_only"])
        except Exception as exc:
            self.connection_verified = False
            self.verified_document_identity = None
            self.status.setPlainText(str(exc))
            self.execute_button.setEnabled(False)

    def execute_next(self):
        if not self.connection_verified:
            self.status.setPlainText("ابتدا اتصال AutoCAD را بررسی کنید.")
            self.execute_button.setEnabled(False)
            return
        if self.next_operation >= len(self.operations):
            self.status.setPlainText("همه عملیات صف ارسال شده‌اند.")
            self.execute_button.setEnabled(False)
            self.stop_button.setEnabled(False)
            return

        # Re-parse the entire input to prevent executing a stale or edited queue.
        try:
            current_operations = parse_persian_commands(self.command_input.toPlainText())
        except Exception as exc:
            self.stop()
            self.status.setPlainText(f"صف فعلی معتبر نیست؛ هیچ عملیات جدیدی اجرا نشد: {exc}")
            return

        if current_operations != self.operations:
            self.stop()
            self.status.setPlainText(
                "متن دستورها پس از پیش‌نمایش تغییر کرده است. صف قبلی اجرا نشد؛ "
                "دوباره «بررسی و پیش‌نمایش صف» را بزنید."
            )
            return

        try:
            _app, doc = get_active_autocad_document()
        except Exception as exc:
            self.connection_verified = False
            self.verified_document_identity = None
            self.execute_button.setEnabled(False)
            self.status.setPlainText(str(exc))
            return

        if document_identity(doc) != self.verified_document_identity:
            self.connection_verified = False
            self.verified_document_identity = None
            self.execute_button.setEnabled(False)
            self.status.setPlainText("سند فعال پس از بررسی اتصال تغییر کرده است؛ دوباره اتصال AutoCAD را بررسی کنید.")
            return

        details = connection_details(_app, doc)
        if details["read_only"]:
            self.connection_verified = False
            self.execute_button.setEnabled(False)
            self.status.setPlainText("نقشه فعال فقط‌خواندنی است یا وضعیت نوشتن آن نامشخص است؛ صف متوقف شد.")
            return

        if self.drawing_name is None:
            self.drawing_name = doc.Name
        elif doc.Name != self.drawing_name:
            self.stop()
            self.status.setPlainText(
                f"سند فعال عوض شده است (سند شروع صف: {self.drawing_name}، "
                f"سند فعلی: {doc.Name}). ادامه صف برای جلوگیری از ترسیم در نقشه اشتباه متوقف شد."
            )
            return

        operation = self.operations[self.next_operation]
        answer = QMessageBox.question(
            self,
            f"تأیید عملیات {self.next_operation + 1} از {len(self.operations)}",
            f"این عملیات در نقشه فعال زیر اجرا شود؟\n\n{doc.Name}\n\n"
            f"{operation.description}\n\n"
            "برای هر عملیات باید جداگانه تأیید کنید.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            self.stop()
            self.status.setPlainText("صف به درخواست کاربر متوقف شد؛ عملیات تأییدنشده ارسال نشد.")
            return

        try:
            doc.SendCommand(operation.autocad_command())
            self.next_operation += 1
            if self.next_operation == len(self.operations):
                self.status.setPlainText(
                    f"همه {len(self.operations)} عملیات به نقشه «{doc.Name}» ارسال شدند. "
                    "نتیجه را در AutoCAD بررسی کنید."
                )
                self.execute_button.setEnabled(False)
                self.stop_button.setEnabled(False)
            else:
                self.status.setPlainText(
                    f"عملیات {self.next_operation} از {len(self.operations)} ارسال شد.\n"
                    f"مرحله بعد: {self.operations[self.next_operation].description}\n"
                    "برای ادامه، دوباره دکمه «تأیید و ترسیم مورد بعدی» را بزنید؛ "
                    "یا صف را متوقف کنید."
                )
        except Exception as exc:
            self.stop()
            self.status.setPlainText(f"ارسال فرمان ناموفق بود؛ صف متوقف شد: {exc}")

    def stop(self):
        remaining = max(0, len(self.operations) - self.next_operation)
        self.operations = []
        self.next_operation = 0
        self.drawing_name = None
        self.connection_verified = False
        self.verified_document_identity = None
        self.execute_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self.status.setPlainText(
            f"صف متوقف شد؛ {remaining} عملیات ارسال‌نشده لغو شدند. "
            "فرمان‌هایی که قبلاً به AutoCAD ارسال شده‌اند ممکن است همچنان در حال اجرا باشند."
        )


def main():
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
