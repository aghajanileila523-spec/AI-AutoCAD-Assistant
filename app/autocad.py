from __future__ import annotations

import sys


def get_active_autocad_document():
    """Return the active AutoCAD COM application and document on Windows."""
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
        read_only = False
    return {
        "version": version,
        "name": str(document.Name),
        "path": full_name or "نقشه هنوز ذخیره نشده یا مسیر در دسترس نیست",
        "read_only": read_only,
    }
