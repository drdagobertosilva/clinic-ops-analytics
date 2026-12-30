"""Decision 6 from the outside: what a run leaves on disk when a control fails, when a source does not load,
and which data is allowed to leave the warehouse. Runs on the micro clinic of test_pipeline.py.

    python -m unittest discover tests
"""
import csv, glob, importlib, os, re, sqlite3, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_pipeline import make_fixture
from test_synthetic import fresh


class ControlsBlockReportsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        _, self.build, self.validate, self.data, self.db_path, self.dash = fresh(tmp.name)
        make_fixture(self.data)
        self.bi = os.path.join(os.path.dirname(self.db_path), "bi")

    def exported(self):
        return sorted(os.path.basename(p) for p in glob.glob(os.path.join(self.bi, "*.csv")))

    def failed_controls(self):
        con = sqlite3.connect(self.db_path)
        try:
            return {name for name, ok, _ in self.validate.run(con)[1] if ok is False}
        finally:
            con.close()

    def write(self, name, text):
        with open(os.path.join(self.data, *name.split("/")), "w", encoding="utf-8") as fh:
            fh.write(text)

    def break_control_figure(self):
        self.write("control_figures.json", '{"legacy_payments_total": 1}')

    # ---------------------------------------------------------------- exports
    def test_good_run_exports_for_bi(self):
        self.assertEqual(self.build.main([]), 0)
        self.assertIn("v_schedule_monthly.csv", self.exported())

    def test_failed_control_exports_nothing(self):
        self.break_control_figure()
        self.assertEqual(self.build.main([]), 1)
        self.assertEqual(self.exported(), [])

    def test_failed_control_withdraws_the_previous_export(self):
        self.build.main([])
        self.break_control_figure()
        self.build.main([])
        self.assertEqual(self.exported(), [])

    def test_export_holds_no_patient_level_rows(self):                # decision 1 reaches the BI files too
        self.build.main([])
        for path in glob.glob(os.path.join(self.bi, "*.csv")):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertIsNone(re.search(r"\b[pt][0-9a-f]{16}\b", text), path)
            self.assertNotIn("patient_key", text.split("\n")[0], path)

    # ---------------------------------------------------------------- sources that do not load
    def test_required_source_that_crashes_blocks_reports(self):
        self.write("new_ehr/payments.json", "{broken")
        self.assertEqual(self.build.main([]), 1)
        self.assertEqual(self.exported(), [])
        self.assertIn("Required sources loaded", self.failed_controls())
        self.assertEqual(self.dash.main([]), 1)

    def test_required_source_that_is_missing_blocks_reports(self):
        for path in glob.glob(os.path.join(self.data, "new_ehr", "*")):
            os.remove(path)
        self.assertEqual(self.build.main([]), 1)
        self.assertIn("Required sources loaded", self.failed_controls())

    def test_optional_source_that_crashes_does_not_block(self):       # the pulse reports it instead
        self.write("crm/contacts.csv", "wrong_header\nx\n")
        self.assertEqual(self.build.main([]), 0)
        con = sqlite3.connect(self.db_path)
        self.addCleanup(con.close)
        self.assertEqual(self.dash.load_errors(con), ["crm"])


class PulseHonestyTest(unittest.TestCase):
    """The 'nothing is broken' line must not claim more than what was checked."""

    def answer(self, controls):
        with tempfile.TemporaryDirectory() as tmp:
            dash = fresh(tmp)[5]
        week = dict.fromkeys(("collections", "hours", "utilisation", "no_show_rate", "no_show", "attended",
                              "new_patients", "ad_cost"), None) | {"booked": {}}
        recent = {"EHR (new)": "2026-10-30", "Bank": "2026-10-30", "Card POS": "2026-10-30"}
        end = importlib.import_module("datetime").date(2026, 11, 1)
        return dash.questions([week] * 5, [], recent, [], controls, end)[-1][1]

    def test_skipped_control_is_named(self):
        text = self.answer([("A", True, ""), ("P&L = accounting file", None, "")])
        self.assertIn("1 of 2 controls pass (skipped: P&L = accounting file)", text)

    def test_counts_the_controls_that_ran(self):
        self.assertIn("all 2 controls pass", self.answer([("A", True, ""), ("B", True, "")]))


if __name__ == "__main__":
    unittest.main()
