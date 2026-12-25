import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class ReportTests(unittest.TestCase):
    def run_cli(self, source, dest, mode):
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("file-org.py")), "--cli"],
            input=f"{source}\nexisting\n{dest}\n{mode}\nyes\n",
            capture_output=True, encoding="utf-8", check=True,
        )
        self.assertIn("Report saved", result.stdout)

    def test_copy_counts_successful_files_and_preserves_previous_reports(self):
        with TemporaryDirectory() as folder:
            source = Path(folder)
            dest = source / "sorted"
            (dest / "PDF").mkdir(parents=True)
            (dest / "PDF" / "old.pdf").write_text("keep")
            for name in ("old.pdf", "new.pdf", "one.JPG", "two.png", "unknown"):
                (source / name).write_text("data")

            self.run_cli(source, dest, "copy")
            first, = dest.glob("*.txt")
            report = first.read_text(encoding="utf-8")
            self.assertIn(f"Source: {source}", report)
            self.assertIn(f"Destination: {dest}", report)
            self.assertRegex(report, r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")
            for line in ("Copied: 4", "Skipped: 1", "PDF: 1", "PHOTOS: 2", "OTHERS: 1"):
                self.assertIn(line, report.splitlines())
            self.assertEqual((dest / "PDF" / "old.pdf").read_text(), "keep")

            self.run_cli(source, dest, "copy")
            second, = set(dest.glob("*.txt")) - {first}
            self.assertEqual(first.read_text(encoding="utf-8"), report)
            self.assertIn("Skipped: 5", second.read_text(encoding="utf-8"))

    def test_move_report(self):
        with TemporaryDirectory() as folder:
            source = Path(folder)
            dest = source / "sorted"
            dest.mkdir()
            (source / "one.pdf").write_text("data")
            self.run_cli(source, dest, "move")
            report, = dest.glob("*.txt")
            self.assertIn("Moved: 1", report.read_text(encoding="utf-8"))
            self.assertFalse((source / "one.pdf").exists())
            self.assertEqual((dest / "PDF" / "one.pdf").read_text(), "data")
