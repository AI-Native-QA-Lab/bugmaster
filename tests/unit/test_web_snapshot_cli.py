import io
import json
import pathlib
import tempfile
import unittest

from bugmaster_core.web_snapshot_cli import main


class WebSnapshotCliTests(unittest.TestCase):
    def write_snapshot(self, root, content):
        path = pathlib.Path(root) / "snapshot.html"
        path.write_text(content, encoding="utf-8")
        return path

    def test_reads_local_html_snapshot_and_emits_discovery_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_snapshot(directory, '<a href="/orders?sort=private">Orders</a>')
            output = io.StringIO()
            errors = io.StringIO()
            result = main([str(path), "--page-url", "https://orders.example.test/", "--source-ref", "snapshot:orders"], output, errors)

        self.assertEqual(result, 0)
        self.assertEqual(errors.getvalue(), "")
        inventory = json.loads(output.getvalue())
        self.assertEqual(inventory["sourceRef"], "snapshot:orders")
        self.assertEqual(inventory["features"][0]["targetRef"], "https://orders.example.test/orders")
        self.assertNotIn("private", output.getvalue())

    def test_defaults_source_ref_to_local_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_snapshot(directory, "<html></html>")
            output = io.StringIO()
            result = main([str(path), "--page-url", "https://orders.example.test/"], output, io.StringIO())

        self.assertEqual(result, 0)
        self.assertEqual(json.loads(output.getvalue())["sourceRef"], "snapshot.html")

    def test_unreadable_or_invalid_snapshot_returns_error_without_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = pathlib.Path(directory) / "missing.html"
            output = io.StringIO()
            errors = io.StringIO()
            result = main([str(missing), "--page-url", "https://orders.example.test/"], output, errors)

        self.assertEqual(result, 2)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("cannot read local HTML snapshot", errors.getvalue())

        with tempfile.TemporaryDirectory() as directory:
            path = self.write_snapshot(directory, "<a href='/orders'>Orders</a>")
            output = io.StringIO()
            errors = io.StringIO()
            result = main([str(path), "--page-url", "file:///etc/passwd"], output, errors)

        self.assertEqual(result, 2)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("target-url-invalid", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
