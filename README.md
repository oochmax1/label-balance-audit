# label-balance-audit

`label-balance-audit` audits JSONL classification exports before training. It catches labels that appear too rarely and record ids that carry more than one label.

## What it checks
- Parses one JSON object per line and expects `id` and `label` string fields.
- Stores rows in SQLite so counts and duplicate checks do not depend on Python memory.
- Reports every label below `--min-count`.
- Lists record ids with conflicting labels, not just repeated rows.
- Ignores blank lines in JSONL exports.
- Fails with a clear message when a line is malformed.

## Usage
```sh
labelaudit train.jsonl --min-count 20
```

Example output:
```text
records=5 labels=3
rare labels (<20):
  billing 2
conflicts:
  doc-7: invoice, receipt
```

Use a file-backed database when you want to inspect the staging table:
```sh
labelaudit train.jsonl --min-count 50 --db audit.sqlite3
```

## Edge cases
- Duplicate rows with the same id and same label are allowed.
- Empty or missing `id`/`label` values stop the run.
- Labels are compared exactly after trimming surrounding whitespace.
- `--fail-on-conflict` returns exit code 1 when conflicts exist.

## Tests
```sh
python -m unittest discover -s tests -v
```
