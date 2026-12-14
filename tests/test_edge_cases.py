import unittest

from labelaudit.audit import AuditStore, LabelRecord


class EdgeCaseTest(unittest.TestCase):
    def test_same_label_duplicate_is_not_conflict(self) -> None:
        store = AuditStore.open()
        try:
            store.add_many([
                LabelRecord('a', 'spam', 1),
                LabelRecord('a', 'spam', 2),
            ])
            self.assertEqual(store.conflicts(), [])
        finally:
            store.close()

    def test_min_count_must_be_positive(self) -> None:
        store = AuditStore.open()
        try:
            with self.assertRaises(ValueError):
                store.rare_labels(0)
        finally:
            store.close()
