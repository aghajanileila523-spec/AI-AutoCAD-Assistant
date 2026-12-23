import sys
import types
import unittest
from unittest.mock import Mock, patch

from app.autocad import (
    connection_details,
    document_identity,
    get_active_autocad_document,
)


class AutoCADDiagnosticsTests(unittest.TestCase):
    def test_identity_prefers_full_path_and_ignores_case(self):
        doc = Mock(Name="Plan.dwg", FullName=r"C:\CAD\Plan.dwg")
        self.assertEqual(document_identity(doc), r"c:\cad\plan.dwg")

    def test_identity_falls_back_to_document_name(self):
        class UnsavedDocument:
            Name = "Unsaved.dwg"

            @property
            def FullName(self):
                raise AttributeError()

        self.assertEqual(document_identity(UnsavedDocument()), "unsaved.dwg")

    def test_connection_details_report_read_only(self):
        app = Mock(Version="24.1s")
        doc = Mock(Name="Test.dwg", FullName=r"C:\CAD\Test.dwg", ReadOnly=True)
        details = connection_details(app, doc)
        self.assertEqual(details["version"], "24.1s")
        self.assertEqual(details["name"], "Test.dwg")
        self.assertTrue(details["read_only"])

    def test_unknown_read_only_status_fails_closed(self):
        class DocumentWithUnknownWriteStatus:
            Name = "Unknown.dwg"
            FullName = r"C:\\CAD\\Unknown.dwg"

            @property
            def ReadOnly(self):
                raise RuntimeError("COM property unavailable")

        details = connection_details(Mock(Version="24.1s"), DocumentWithUnknownWriteStatus())
        self.assertTrue(details["read_only"])

    def test_connection_rejects_non_windows(self):
        with patch("app.autocad.sys.platform", "linux"):
            with self.assertRaisesRegex(RuntimeError, "فقط روی Windows"):
                get_active_autocad_document()

    def test_connection_explains_missing_pywin32(self):
        with patch("app.autocad.sys.platform", "win32"), patch.dict(
            sys.modules, {"win32com": None, "win32com.client": None}
        ):
            with self.assertRaisesRegex(RuntimeError, "pywin32"):
                get_active_autocad_document()

    def test_connection_returns_active_document(self):
        document = Mock()
        application = Mock(ActiveDocument=document)
        client = types.ModuleType("win32com.client")
        client.GetActiveObject = Mock(return_value=application)
        package = types.ModuleType("win32com")
        package.client = client
        with patch("app.autocad.sys.platform", "win32"), patch.dict(
            sys.modules, {"win32com": package, "win32com.client": client}
        ):
            app, doc = get_active_autocad_document()
        self.assertIs(app, application)
        self.assertIs(doc, document)
        client.GetActiveObject.assert_called_once_with("AutoCAD.Application")


if __name__ == "__main__":
    unittest.main()
