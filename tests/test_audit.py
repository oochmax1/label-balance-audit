import tempfile
import unittest
from pathlib import Path

from labelaudit.audit import AuditStore, LabelRecord, parse_jsonl


class ParseJsonlTest(unittest.TestCase):
    def write_file(self, text: str) -> Path:
        handle = tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False, encoding='utf-8')
        with handle:
            handle.write(text)
        return Path(handle.name)

    def test_skips_blank_lines(self) -> None:
        path = self.write_file('\n{"id": "a", "label": "spam"}\n\n')
        records = list(parse_jsonl(path))
        self.assertEqual(records, [LabelRecord('a', 'spam', 2)])
        path.unlink()

    def test_rejects_invalid_json(self) -> None:
        path = self.write_file('{"id": "a", "label": "spam"}\nnot json\n')
        with self.assertRaisesRegex(ValueError, 'line 2'):
            list(parse_jsonl(path))
        path.unlink()

    def test_rejects_missing_label(self) -> None:
        path = self.write_file('{"id": "a"}\n')
        with self.assertRaisesRegex(ValueError, 'label must be'):
            list(parse_jsonl(path))
        path.unlink()


class AuditStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = AuditStore.open()

    def tearDown(self) -> None:
        self.store.close()

    def test_counts_rare_labels(self) -> None:
        self.store.add_many([
            LabelRecord('a', 'spam', 1),
            LabelRecord('b', 'spam', 2),
            LabelRecord('c', 'ham', 3),
        ])
        self.assertEqual(self.store.rare_labels(2), [('ham', 1)])

    def test_reports_conflicting_duplicates(self) -> None:
        self.store.add_many([
            LabelRecord('a', 'spam', 1),
            LabelRecord('a', 'ham', 2),
            LabelRecord('b', 'spam', 3),
        ])
        self.assertEqual(self.store.conflicts(), [('a', ('ham', 'spam'))])

    def test_same_label_duplicate_is_not_conflict(self) -> None:
        self.store.add_many([
            LabelRecord('a', 'spam', 1),
            LabelRecord('a', 'spam', 2),
        ])
        self.assertEqual(self.store.conflicts(), [])
