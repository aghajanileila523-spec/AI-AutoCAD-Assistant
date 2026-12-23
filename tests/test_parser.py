import unittest

from app.commands import parse_persian_command, parse_persian_commands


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

    def test_accept_persian_decimal_separator(self):
        op = parse_persian_command("دایره مرکز ۱٫۵,۲ شعاع ۳")
        self.assertEqual(op.values, (1.5, 2.0, 3.0))

    def test_reject_zero_width_rectangle(self):
        with self.assertRaises(ValueError):
            parse_persian_command("مستطیل از 5,0 تا 5,20")

    def test_reject_unsupported_command(self):
        with self.assertRaises(ValueError):
            parse_persian_command("لایه معماری بساز")

    def test_autocad_command_contains_only_numeric_geometry(self):
        op = parse_persian_command("خط از 0,0 تا 10,20")
        self.assertEqual(op.autocad_command(), "_.LINE\n0.000000,0.000000\n10.000000,20.000000\n\n")

    def test_parse_multiple_commands_in_order(self):
        operations = parse_persian_commands(
            "خط از ۰,۰ تا ۱۰,۰\nدایره مرکز ۵,۵ شعاع ۲\nمستطیل از ۰,۰ تا ۴,۳"
        )
        self.assertEqual([op.kind for op in operations], ["line", "circle", "rectangle"])

    def test_batch_reports_invalid_line_number(self):
        with self.assertRaisesRegex(ValueError, "خط 2"):
            parse_persian_commands("خط از 0,0 تا 1,1\nدایره مرکز 0,0 شعاع 0")

    def test_batch_rejects_empty_input(self):
        with self.assertRaises(ValueError):
            parse_persian_commands("  \n")

    def test_batch_limits_operation_count(self):
        with self.assertRaises(ValueError):
            parse_persian_commands("\n".join(["خط از 0,0 تا 1,1"] * 3), max_operations=2)

    def test_polyline_command_generation(self):
        op = parse_persian_command("چندخطی از ۰,۰ تا ۱۰,۰ تا ۱۰,۱۰")
        self.assertEqual(op.kind, "polyline")
        self.assertEqual(
            op.autocad_command(),
            "_.PLINE\n0.000000,0.000000\n10.000000,0.000000\n10.000000,10.000000\n\n",
        )

    def test_polyline_rejects_invalid_coordinates(self):
        for command in ("چندخطی از 0,0", "چندخطی از 0,0 تا 0,0 تا 10,10"):
            with self.subTest(command=command), self.assertRaises(ValueError):
                parse_persian_command(command)

    def test_three_point_arc_command(self):
        op = parse_persian_command("قوس از ۰,۰ از ۵۰,۵۰ تا ۱۰۰,۰")
        self.assertEqual(op.kind, "arc")
        self.assertEqual(
            op.autocad_command(),
            "_.ARC\n0.000000,0.000000\n50.000000,50.000000\n100.000000,0.000000\n",
        )

    def test_arc_rejects_collinear_points(self):
        with self.assertRaises(ValueError):
            parse_persian_command("قوس از 0,0 از 5,5 تا 10,10")

    def test_linear_dimension_command(self):
        op = parse_persian_command("اندازه‌گذاری از ۰,۰ تا ۱۰۰,۰ در ۵۰,۲۰")
        self.assertEqual(op.kind, "dimension")
        self.assertEqual(
            op.autocad_command(),
            "_.DIMLINEAR\n0.000000,0.000000\n100.000000,0.000000\n50.000000,20.000000\n",
        )

    def test_dimension_rejects_identical_points(self):
        with self.assertRaises(ValueError):
            parse_persian_command("اندازه‌گذاری از 10,10 تا 10,10 در 20,20")

    def test_create_layer_command(self):
        op = parse_persian_command("لایه بساز ARCH_WALLS")
        self.assertEqual(op.kind, "layer")
        self.assertEqual(op.text, "ARCH_WALLS")
        self.assertEqual(
            op.autocad_command(),
            "_.-LAYER\n_M\nARCH_WALLS\n\n",
        )

    def test_layer_name_rejects_command_injection(self):
        for command in ("لایه بساز ARCH;ERASE", "لایه بساز 123BAD", "لایه بساز A B"):
            with self.subTest(command=command), self.assertRaises(ValueError):
                parse_persian_command(command)


if __name__ == "__main__":
    unittest.main()
