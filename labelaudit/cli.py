'''Command-line entry point for label auditing.'''
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .audit import AuditStore, parse_jsonl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='labelaudit',
        description='Audit JSONL classification labels for rare classes and conflicts.',
    )
    parser.add_argument('jsonl', type=Path, help='JSONL file with id and label fields')
    parser.add_argument('--min-count', type=int, default=20, help='minimum healthy label count')
    parser.add_argument('--db', type=Path, default=None, help='optional SQLite database path')
    parser.add_argument(
        '--fail-on-conflict',
        action='store_true',
        help='exit with status 1 when conflicting labels are found',
    )
    return parser


def audit_file(
    path: Path,
    min_count: int,
    database: Path | None = None,
) -> dict[str, object]:
    store = AuditStore.open(str(database) if database else ':memory:')
    try:
        store.add_many(parse_jsonl(path))
        return {
            'records': store.count_records(),
            'labels': len(store.label_counts()),
            'rare': store.rare_labels(min_count),
            'conflicts': store.conflicts(),
            'min_count': min_count,
        }
    finally:
        store.close()


def format_report(summary: dict[str, object]) -> str:
    lines = ['records=' + str(summary['records']) + ' labels=' + str(summary['labels'])]
    rare = summary['rare']
    lines.append('rare labels (<' + str(summary['min_count']) + '):')
    if rare:
        for label, count in rare:  # type: ignore[misc]
            lines.append(f'  {label} {count}')
    else:
        lines.append('  none')
    conflicts = summary['conflicts']
    lines.append('conflicts:')
    if conflicts:
        for record_id, labels in conflicts:  # type: ignore[misc]
            lines.append(f'  {record_id}: ' + ', '.join(labels))
    else:
        lines.append('  none')
    return '\n'.join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.min_count < 1:
        parser.error('--min-count must be at least 1')
    try:
        summary = audit_file(args.jsonl, args.min_count, args.db)
    except (OSError, ValueError) as exc:
        print(f'labelaudit: {exc}', file=sys.stderr)
        return 2
    print(format_report(summary))
    if args.fail_on_conflict and summary['conflicts']:
        return 1
    return 0
