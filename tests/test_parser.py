import unittest

from app.commands import parse_persian_command


class PersianCommandParserTests(unittest.TestCase):
    def test_line_with_persian_digits(self):
        op = parse_persian_command("خط از ۰,۰ تا ۱۰۰,۰")
        self.assertEqual(op.kind, "line")
        self.assertEqual(op.values, (0.0, 0.0, 100.0, 0.0))

    def test_rectangle(self):
        op = parse_persian_command("مستطیل از 0,0 تا 100,50")
        self.assertEqual(op.kind, "rectangle")

    def test_circle(self):
        op = parse_persian_command("دایره مرکز 50,50 شعاع 20")
        self.assertEqual(op.kind, "circle")
        self.assertEqual(op.values, (50.0, 50.0, 20.0))

    def test_reject_zero_radius(self):
        with self.assertRaises(ValueError):
            parse_persian_command("دایره مرکز 0,0 شعاع 0")

    def test_reject_same_line_points(self):
        with self.assertRaises(ValueError):
            parse_persian_command("خط از 2,2 تا 2,2")


if __name__ == "__main__":
    unittest.main()
