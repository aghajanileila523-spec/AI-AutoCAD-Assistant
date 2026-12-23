from __future__ import annotations

import sys


def get_active_autocad_document():
    """Return the active AutoCAD COM application and document on Windows."""
    if sys.platform != "win32":
        raise RuntimeError("اتصال مستقیم فقط روی Windows پشتیبانی می‌شود.")

    try:
        import win32com.client
    except ImportError as exc:
        raise RuntimeError(
            "کتابخانه اتصال ویندوز نصب نیست. در پوشه پروژه install_and_run.bat را اجرا کنید "
            "تا pywin32 نصب شود."
        ) from exc

    try:
        app = win32com.client.GetActiveObject("AutoCAD.Application")
    except Exception as exc:
        raise RuntimeError(
            "نمونه فعال AutoCAD پیدا نشد. AutoCAD 2022 را باز کنید، یک نقشه باز کنید "
            "و دستیار و AutoCAD را با سطح دسترسی یکسان اجرا کنید."
        ) from exc

    try:
        document = app.ActiveDocument
    except Exception as exc:
        raise RuntimeError(
            "به AutoCAD وصل شدیم، اما سند فعالی در دسترس نیست. یک نقشه را در AutoCAD باز کنید."
        ) from exc
    if document is None:
        raise RuntimeError("به AutoCAD وصل شدیم، اما سند فعالی باز نیست.")
    return app, document


def document_identity(document) -> str:
    """Prefer the full drawing path so same-named drawings are distinguishable."""
    try:
        full_name = str(document.FullName).strip()
    except Exception:
        full_name = ""
    if full_name:
        return full_name.casefold()
    return str(document.Name).casefold()


def connection_details(application, document) -> dict[str, str | bool]:
    """Read diagnostic properties without making assumptions about optional COM fields."""
    try:
        version = str(application.Version)
    except Exception:
        version = "نامشخص"
    try:
        full_name = str(document.FullName).strip()
    except Exception:
        full_name = ""
    try:
        read_only = bool(document.ReadOnly)
    except Exception:
        # Fail closed: never permit drawing if the document's write status is unknown.
        read_only = True
    return {
        "version": version,
        "name": str(document.Name),
        "path": full_name or "نقشه هنوز ذخیره نشده یا مسیر در دسترس نیست",
        "read_only": read_only,
    }
