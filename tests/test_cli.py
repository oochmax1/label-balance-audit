import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from labelaudit.cli import main


class CliTest(unittest.TestCase):
    def write_file(self, text: str) -> Path:
        handle = tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False, encoding='utf-8')
        with handle:
            handle.write(text)
        return Path(handle.name)

    def test_reports_rare_labels(self) -> None:
        path = self.write_file('{"id": "a", "label": "spam"}\n{"id": "b", "label": "ham"}\n')
        output = io.StringIO()
        with redirect_stdout(output):
            code = main([str(path), '--min-count', '2'])
        self.assertEqual(code, 0)
        self.assertIn('rare labels (<2):', output.getvalue())
        self.assertIn('  spam 1', output.getvalue())
        path.unlink()

    def test_fail_on_conflict_returns_one(self) -> None:
        path = self.write_file('{"id": "a", "label": "spam"}\n{"id": "a", "label": "ham"}\n')
        with redirect_stdout(io.StringIO()):
            code = main([str(path), '--fail-on-conflict'])
        self.assertEqual(code, 1)
        path.unlink()

    def test_missing_file_returns_two(self) -> None:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code = main(['does-not-exist.jsonl'])
        self.assertEqual(code, 2)
