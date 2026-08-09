'''SQLite-backed checks for JSONL classification labels.'''
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator


@dataclass(frozen=True)
class LabelRecord:
    record_id: str
    label: str
    line_no: int


def parse_jsonl(path: Path) -> Iterator[LabelRecord]:
    with path.open('r', encoding='utf-8') as handle:
        for line_no, raw in enumerate(handle, start=1):
            text = raw.strip()
            if not text:
                continue
            try:
                payload = json.loads(text)
            except json.JSONDecodeError as exc:
                raise ValueError(f'line {line_no}: invalid JSON') from exc
            if not isinstance(payload, dict):
                raise ValueError(f'line {line_no}: expected a JSON object')
            record_id = payload.get('id')
            label = payload.get('label')
            if not isinstance(record_id, str) or not record_id.strip():
                raise ValueError(f'line {line_no}: id must be a non-empty string')
            if not isinstance(label, str) or not label.strip():
                raise ValueError(f'line {line_no}: label must be a non-empty string')
            yield LabelRecord(record_id.strip(), label.strip(), line_no)


class AuditStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    @classmethod
    def open(cls, database: str = ':memory:') -> 'AuditStore':
        store = cls(sqlite3.connect(database))
        store.initialize()
        return store

    def initialize(self) -> None:
        self.connection.execute(
            '''
            CREATE TABLE IF NOT EXISTS records (
                record_id TEXT NOT NULL,
                label TEXT NOT NULL,
                line_no INTEGER NOT NULL
            )
            '''
        )
        self.connection.execute(
            'CREATE INDEX IF NOT EXISTS records_label_idx ON records(label)'
        )
        self.connection.commit()

    def add(self, record: LabelRecord) -> None:
        self.connection.execute(
            'INSERT INTO records (record_id, label, line_no) VALUES (?, ?, ?)',
            (record.record_id, record.label, record.line_no),
        )

    def add_many(self, records: Iterable[LabelRecord]) -> None:
        self.connection.executemany(
            'INSERT INTO records (record_id, label, line_no) VALUES (?, ?, ?)',
            ((record.record_id, record.label, record.line_no) for record in records),
        )
        self.connection.commit()

    def count_records(self) -> int:
        row = self.connection.execute('SELECT COUNT(*) FROM records').fetchone()
        return int(row[0])

    def label_counts(self) -> list[tuple[str, int]]:
        rows = self.connection.execute(
            'SELECT label, COUNT(*) FROM records '
            'GROUP BY label ORDER BY COUNT(*), label'
        ).fetchall()
        return [(str(label), int(count)) for label, count in rows]

    def rare_labels(self, min_count: int) -> list[tuple[str, int]]:
        if min_count < 1:
            raise ValueError('min_count must be at least 1')
        return [
            (label, count)
            for label, count in self.label_counts()
            if count < min_count
        ]

    def conflicts(self) -> list[tuple[str, tuple[str, ...]]]:
        rows = self.connection.execute(
            '''
            SELECT record_id
            FROM records
            GROUP BY record_id
            HAVING COUNT(DISTINCT label) > 1
            ORDER BY record_id
            '''
        ).fetchall()
        conflicts: list[tuple[str, tuple[str, ...]]] = []
        for (record_id,) in rows:
            labels = self.connection.execute(
                'SELECT DISTINCT label FROM records '
                'WHERE record_id = ? ORDER BY label',
                (record_id,),
            ).fetchall()
            conflicts.append(
                (str(record_id), tuple(str(label) for (label,) in labels))
            )
        return conflicts

    def close(self) -> None:
        self.connection.close()
