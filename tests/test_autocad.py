import unittest
from unittest.mock import Mock

from app.autocad import connection_details, document_identity


class AutoCADDiagnosticsTests(unittest.TestCase):
    def test_identity_prefers_full_path_and_ignores_case(self):
        doc = Mock(Name="Plan.dwg", FullName=r"C:\\CAD\\Plan.dwg")
        self.assertEqual(document_identity(doc), r"c:\\cad\\plan.dwg")

    def test_identity_falls_back_to_document_name(self):
        class UnsavedDocument:
            Name = "Unsaved.dwg"
            @property
            def FullName(self):
                raise AttributeError()
        self.assertEqual(document_identity(UnsavedDocument()), "unsaved.dwg")

    def test_connection_details_report_read_only(self):
        app = Mock(Version="24.1s")
        doc = Mock(Name="Test.dwg", FullName=r"C:\\CAD\\Test.dwg", ReadOnly=True)
        details = connection_details(app, doc)
        self.assertEqual(details["version"], "24.1s")
        self.assertEqual(details["name"], "Test.dwg")
        self.assertTrue(details["read_only"])


if __name__ == "__main__":
    unittest.main()
