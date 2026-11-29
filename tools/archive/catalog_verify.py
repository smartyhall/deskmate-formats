"""Verify a private document catalog without changing it.

Checks schema integrity, exact page enumeration, derivative source binding,
processing receipts, full-text precedence consistency and, when asked, the
source files on disk. It reports problems; it never repairs them, because a
repair would need its own evidence.
"""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

SCHEMA_VERSION = 1
FTS_METHODS = {'reviewed-correction', 'source-text', 'embedded-text', 'raw-ocr', 'none'}
DERIVATIVE_TABLES = ('page', 'ocr_page', 'transcription', 'receipt')


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def sha256_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def check(db, originals=None, hashes=False, issue_limit=100):
    issues = []

    def note(kind, detail, sample=None):
        issues.append({'check': kind, 'detail': detail, 'sample': sample or []})

    integrity = db.execute('PRAGMA integrity_check').fetchone()[0]
    if integrity != 'ok':
        note('integrity', integrity)
    foreign = db.execute('PRAGMA foreign_key_check').fetchall()
    if foreign:
        note('foreign-keys', f'{len(foreign)} violation(s)', [list(row) for row in foreign[:10]])

    documents = db.execute(
        'SELECT id, number, sha256, size, page_count, archive_path FROM document').fetchall()
    by_id = {row[0]: row for row in documents}
    pages = {}
    for document_id, page_number, kind, source in db.execute(
            'SELECT document_id, page_number, kind, source_sha256 FROM page'):
        pages.setdefault(document_id, []).append((page_number, kind, source))

    enumerated = 0
    mismatched = []
    unbound = 0
    for document_id, number, sha256, _size, expected, _path in documents:
        rows = pages.get(document_id, [])
        numbers = {row[0] for row in rows}
        if isinstance(expected, int) and expected > 0:
            if numbers != set(range(1, expected + 1)):
                mismatched.append({'number': number, 'expected': expected,
                                   'found': len(numbers)})
            else:
                enumerated += 1
        elif not rows:
            mismatched.append({'number': number, 'expected': expected, 'found': 0})
        for _page, _kind, source in rows:
            if source is None:
                unbound += 1
            elif source != sha256:
                unbound += 1
    if mismatched:
        note('page-enumeration', f'{len(mismatched)} document(s) do not enumerate 1..page_count',
             mismatched[:10])
    if unbound:
        note('page-source-binding', f'{unbound} page row(s) not bound to the current source')

    derivative_binding = {}
    for table in DERIVATIVE_TABLES[1:]:
        stale = db.execute(
            f"""SELECT count(*) FROM {table} AS t JOIN document AS d ON d.id=t.document_id
                WHERE t.source_sha256 IS NOT NULL AND t.source_sha256<>d.sha256"""
        ).fetchone()[0]
        legacy = db.execute(
            f'SELECT count(*) FROM {table} WHERE source_sha256 IS NULL').fetchone()[0]
        derivative_binding[table] = {'stale': stale, 'unbound': legacy}
        if stale:
            note(f'{table}-source-binding', f'{stale} row(s) bound to a different source')
        if legacy:
            note(f'{table}-source-binding', f'{legacy} row(s) carry no source binding')

    statuses = dict(db.execute('SELECT status, count(*) FROM receipt GROUP BY status'))
    page_count = db.execute('SELECT count(*) FROM page').fetchone()[0]
    fts_rows = db.execute('SELECT count(*) FROM page_text').fetchone()[0]
    if fts_rows != page_count:
        note('search-index', f'{fts_rows} indexed page(s) for {page_count} page row(s)')
    methods = dict(db.execute('SELECT source, count(*) FROM page_text GROUP BY source'))
    unknown = sorted(set(methods) - FTS_METHODS)
    if unknown:
        note('search-precedence', 'unknown text method(s): ' + ', '.join(unknown))
    empty = db.execute(
        "SELECT count(*) FROM page_text WHERE source<>'none' AND trim(body)=''").fetchone()[0]
    if empty:
        note('search-precedence', f'{empty} indexed page(s) name a method but carry no text')

    duplicate_sources = db.execute(
        'SELECT count(*) FROM (SELECT sha256 FROM document GROUP BY sha256 HAVING count(*)>1)'
    ).fetchone()[0]

    source_report = None
    if originals is not None:
        root = Path(originals).resolve()
        missing, size_mismatch, hash_mismatch, checked = [], [], [], 0
        for document_id, number, sha256, size, _expected, path in documents:
            local = (root / path).resolve()
            if not local.is_relative_to(root) or not local.is_file():
                missing.append(number)
                continue
            if size and local.stat().st_size != size:
                size_mismatch.append(number)
                continue
            if hashes:
                checked += 1
                if sha256_file(local) != sha256:
                    hash_mismatch.append(number)
        if missing:
            note('source-files', f'{len(missing)} source file(s) missing', missing[:10])
        if size_mismatch:
            note('source-size', f'{len(size_mismatch)} source file(s) differ in size',
                 size_mismatch[:10])
        if hash_mismatch:
            note('source-hash', f'{len(hash_mismatch)} source file(s) differ in content',
                 hash_mismatch[:10])
        source_report = {'originals': str(root), 'hashed': checked,
                         'missing': len(missing), 'size_mismatch': len(size_mismatch),
                         'hash_mismatch': len(hash_mismatch)}

    return {
        'schema_version': SCHEMA_VERSION,
        'generated_utc': utc(),
        'ok': not issues,
        'catalog': {'documents': len(documents), 'pages': page_count,
                    'enumerated_exactly': enumerated,
                    'duplicate_source_groups': duplicate_sources},
        'receipts': statuses,
        'search_methods': methods,
        'derivative_binding': derivative_binding,
        'sources': source_report,
        'issue_limit': issue_limit,
        'issues': issues,
        'note': 'A clean report means the stored evidence is internally consistent and '
                'bound to the recorded source bytes. It does not establish recognition '
                'accuracy, human review or publication eligibility.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('--originals', type=Path)
    parser.add_argument('--hashes', action='store_true',
                        help='hash every source file, not only compare sizes')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    with closing(sqlite3.connect(f'{args.catalog.resolve().as_uri()}?mode=ro', uri=True)) as db:
        report = check(db, args.originals, args.hashes)
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(text + '\n', encoding='utf-8')
    print(text)
    raise SystemExit(0 if report['ok'] else 1)


if __name__ == '__main__':
    main()
