from pathlib import Path
import tempfile
import unittest

from streamlit.testing.v1 import AppTest

from src.integration import run_integration
from src.preprocessing import PROJECT_ROOT


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run_integration()

    def test_default_and_filtered_views(self):
        app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30).run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.tabs), 5)
        app.multiselect[0].set_value(["AT"]).run()
        app.multiselect[1].set_value(["Vienna"]).run()
        self.assertEqual(len(app.exception), 0)
        app.checkbox[0].check().run()
        app.slider[0].set_value(20).run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("No eligible observations" in warning.value for warning in app.warning))

    def test_missing_business_data_shows_run_instruction(self):
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "app.py"
            script.write_text((PROJECT_ROOT / "app.py").read_text(encoding="utf-8"), encoding="utf-8")
            app = AppTest.from_file(str(script), default_timeout=30).run()
            self.assertEqual(len(app.exception), 0)
            self.assertTrue(any("src.integration" in warning.value for warning in app.warning))


if __name__ == "__main__":
    unittest.main()
