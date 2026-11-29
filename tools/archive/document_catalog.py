"""Build and extend a private, page-level catalog of historical documents.

The catalog keeps document facts separate from archive metadata and project
annotations, imports existing embedded PDF text, extracts native digital text,
and records resumable local OCR derivatives. Private databases, rasters and
text stay outside Git; only reviewed publication derivatives are exported.
"""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import platform
import re
import sqlite3
import subprocess
import sys
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

FAXBACK_PREFIX = 'tandy1000/faxback/'
FAXBACK = re.compile(r'(\d{5})\.(txt|pdf)', re.I)
HEADER_NUMBER = re.compile(r'\s*Fax\s*back\s+Doc\.?\s*#\s*\d+\s*$', re.I)
CONTROL = re.compile(r'[\x00-\x08\x0b\x0e-\x1f\x7f]')
DIAGRAM = re.compile(r'\b(view|assy|assembly|layout|exploded|diagram)\b', re.I)
SCHEMA = """
CREATE TABLE IF NOT EXISTS configuration(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS document(
  id TEXT PRIMARY KEY,
  archive_path TEXT NOT NULL UNIQUE,
  source_url TEXT NOT NULL UNIQUE,
  sha256 TEXT NOT NULL,
  size INTEGER NOT NULL,
  number INTEGER NOT NULL,
  format TEXT NOT NULL,
  catalog_title TEXT,
  printed_title TEXT,
  publisher TEXT,
  printed_date TEXT,
  revision TEXT,
  catalog_numbers TEXT NOT NULL DEFAULT '[]',
  hardware_models TEXT NOT NULL DEFAULT '[]',
  software_products TEXT NOT NULL DEFAULT '[]',
  page_count INTEGER,
  document_type TEXT NOT NULL,
  text_method TEXT,
  text_state TEXT NOT NULL DEFAULT 'none',
  ocr_state TEXT NOT NULL DEFAULT 'none',
  review_state TEXT NOT NULL DEFAULT 'unreviewed',
  publication_state TEXT NOT NULL DEFAULT 'private',
  uncertainties TEXT NOT NULL DEFAULT '[]',
  notes TEXT
);
CREATE INDEX IF NOT EXISTS document_number ON document(number);
CREATE TABLE IF NOT EXISTS field_evidence(
  document_id TEXT NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  field TEXT NOT NULL,
  value TEXT NOT NULL,
  provenance TEXT NOT NULL,
  note TEXT,
  PRIMARY KEY(document_id, field, value, provenance)
);
CREATE TABLE IF NOT EXISTS page(
  document_id TEXT NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  page_number INTEGER NOT NULL,
  source_sha256 TEXT,
  kind TEXT NOT NULL,
  width REAL,
  height REAL,
  image_count INTEGER NOT NULL DEFAULT 0,
  char_count INTEGER NOT NULL DEFAULT 0,
  embedded_text TEXT,
  embedded_sha256 TEXT,
  embedded_method TEXT,
  PRIMARY KEY(document_id, page_number)
);
CREATE INDEX IF NOT EXISTS page_kind ON page(kind);
CREATE TABLE IF NOT EXISTS ocr_page(
  document_id TEXT NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  page_number INTEGER NOT NULL,
  profile TEXT NOT NULL,
  source_sha256 TEXT,
  raster_sha256 TEXT NOT NULL,
  language TEXT NOT NULL,
  engine TEXT NOT NULL,
  engine_version TEXT,
  raw_text TEXT NOT NULL,
  normalized_text TEXT NOT NULL,
  PRIMARY KEY(document_id, page_number, profile)
);
CREATE TABLE IF NOT EXISTS transcription(
  document_id TEXT NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  page_number INTEGER NOT NULL,
  edition TEXT NOT NULL,
  source_sha256 TEXT,
  body TEXT NOT NULL,
  method TEXT NOT NULL,
  reviewer TEXT,
  reviewed_utc TEXT,
  notes TEXT,
  PRIMARY KEY(document_id, page_number, edition)
);
CREATE TABLE IF NOT EXISTS receipt(
  unit TEXT PRIMARY KEY,
  document_id TEXT,
  page_number INTEGER,
  tool TEXT NOT NULL,
  profile TEXT NOT NULL,
  status TEXT NOT NULL,
  detail TEXT,
  updated_utc TEXT NOT NULL,
  source_sha256 TEXT
);
CREATE TABLE IF NOT EXISTS relation(
  document_id TEXT NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  kind TEXT NOT NULL,
  target TEXT NOT NULL,
  evidence TEXT NOT NULL,
  note TEXT,
  PRIMARY KEY(document_id, kind, target, evidence)
);
CREATE VIRTUAL TABLE IF NOT EXISTS page_text USING fts5(
  document_id UNINDEXED,
  page_number UNINDEXED,
  number UNINDEXED,
  title,
  source,
  body,
  tokenize='unicode61 remove_diacritics 2'
);
"""


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def digest_bytes(data):
    return hashlib.sha256(data).hexdigest()


def digest_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def normalize_text(text):
    """Preserve line structure and identifiers; discard only unusable controls."""
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\xa0', ' ')
    text = CONTROL.sub('', text)
    lines = [line.rstrip() for line in text.split('\n')]
    kept, blank = [], 0
    for line in lines:
        if line.strip():
            if blank:
                kept.append('')
            blank = 0
            kept.append(line)
        else:
            blank += 1
    normalized = '\n'.join(kept).strip()
    return normalized + '\n' if normalized else ''


def has_usable_text(value):
    """Whitespace-only output is not recovered text, including a lone newline."""
    return bool((value or '').strip())


def sql_usable(column='normalized_text'):
    # SQLite trim() strips spaces only unless given the full whitespace set.
    return f"length(trim({column}, char(32,9,10,13,11,12))) > 0"


def printed_header(text):
    for line in text.splitlines():
        if not line.strip():
            continue
        header = HEADER_NUMBER.sub('', line).strip()
        return re.sub(r'\s{2,}', '  ', header) or None
    return None


def classify_page(chars, images, failed=False):
    if failed:
        return 'failed'
    if chars >= 30:
        return 'mixed' if images else 'text'
    if chars:
        return 'incomplete'
    return 'image-only' if images else 'blank'


def document_type(number, title, subject):
    text = f'{title or ""} {subject or ""}'.casefold()
    if 'material safety data' in text or 'msds' in text:
        return 'material-safety-data-sheet'
    if 'catalog listing' in text:
        return 'catalog-listing'
    if DIAGRAM.search(title or ''):
        return 'service-diagram'
    if number >= 10000:
        return 'product-service-page'
    return 'technical-support-bulletin'


def sha_short(value):
    return value[:12] if value else None


def connect(path):
    db = sqlite3.connect(path)
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(SCHEMA)
    ensure_source_columns(db)
    return db


DERIVATIVE_TABLES = ('page', 'ocr_page', 'transcription', 'receipt')


def ensure_source_columns(db):
    """Add source binding columns to catalogs created before the invariant."""
    with db:
        for table in DERIVATIVE_TABLES:
            columns = {row[1] for row in db.execute(f'PRAGMA table_info({table})')}
            if 'source_sha256' not in columns:
                db.execute(f'ALTER TABLE {table} ADD COLUMN source_sha256 TEXT')
            if table == 'receipt':
                db.execute("""UPDATE receipt SET source_sha256=(
                    SELECT sha256 FROM document WHERE document.id=receipt.document_id)
                    WHERE source_sha256 IS NULL""")
            else:
                db.execute(f"""UPDATE {table} SET source_sha256=(
                    SELECT sha256 FROM document WHERE document.id={table}.document_id)
                    WHERE source_sha256 IS NULL""")


class SourceIdentityError(ValueError):
    """Raised when an existing document would be rebound to different bytes."""


def receipt(db, unit, status, tool, profile, document_id=None, page_number=None, detail=None):
    source_sha256 = None
    if document_id:
        row = db.execute('SELECT sha256 FROM document WHERE id=?', (document_id,)).fetchone()
        source_sha256 = row[0] if row else None
    with db:
        db.execute('INSERT OR REPLACE INTO receipt '
                   '(unit, document_id, page_number, tool, profile, status, detail, updated_utc, '
                   'source_sha256) VALUES (?,?,?,?,?,?,?,?,?)',
                   (unit, document_id, page_number, tool, profile, status, detail, utc(),
                    source_sha256))


def receipt_is_current(previous, source_sha256):
    """A completed receipt is reusable only for the same exact source bytes."""
    return bool(previous and previous[0] == 'complete' and previous[1] == source_sha256)


def ocr_page_unit(document_id, page_number, profile):
    """OCR receipts are profile-scoped; one page can be retried at another profile."""
    return f'{document_id}:ocr:{page_number}:{profile[:12]}'


def ocr_page_units(document_id, page_number, profile):
    """Also accept the earlier unit key, which recorded the profile only in a column."""
    return (f'{document_id}:ocr:{page_number}',
            ocr_page_unit(document_id, page_number, profile))


def ocr_empty_attempted(db, document_id, page_number, profile):
    """An empty result is a completed attempt, not a page still queued for OCR."""
    units = ocr_page_units(document_id, page_number, profile)
    row = db.execute('SELECT status FROM receipt WHERE unit IN (?,?) AND profile=?',
                     (*units, profile)).fetchone()
    return bool(row and row[0] == 'empty-output')


# ---------------------------------------------------------------------------
# Reconciliation with the existing private index


def read_index(index):
    with closing(sqlite3.connect(f'{index.resolve().as_uri()}?mode=ro', uri=True)) as db:
        rows = db.execute("""
            SELECT url, path, sha256, number, format, display_title,
                   product_candidate, subject_candidate, identity_state,
                   stated_number, text_state, dates_json
            FROM record ORDER BY number, format
        """).fetchall()
        catalogs = {}
        for url, catalog in db.execute('SELECT url, catalog FROM catalog_ref ORDER BY url, catalog'):
            catalogs.setdefault(url, set()).add(catalog)
        return [dict(zip(('url', 'path', 'sha256', 'number', 'format', 'display_title',
                          'product_candidate', 'subject_candidate', 'identity_state',
                          'stated_number', 'text_state', 'dates_json'), row))
                | {'catalogs': sorted(catalogs.get(row[0], ()))}
                for row in rows]


def read_library(library):
    result = {}
    with closing(sqlite3.connect(f'{library.resolve().as_uri()}?mode=ro', uri=True)) as db:
        for analysis_id, sha256, status, detail in db.execute(
                "SELECT id, digest, status, detail FROM analysis WHERE kind='pdf'"):
            result.setdefault(sha256, []).append(
                {'id': analysis_id, 'status': status, 'detail': detail})
    return result


def read_library_pages(library):
    """Load the existing per-page embedded text once, keyed by source digest."""
    result = {}
    with closing(sqlite3.connect(f'{library.resolve().as_uri()}?mode=ro', uri=True)) as db:
        for sha256, page, body in db.execute("""
                SELECT a.digest, d.page, d.body FROM analysis AS a
                JOIN document AS d ON d.analysis_id = a.id
                WHERE a.kind='pdf' ORDER BY a.digest, CAST(d.page AS INTEGER)"""):
            pages = result.setdefault(sha256, {})
            try:
                pages.setdefault(int(page), body)
            except (TypeError, ValueError):
                continue
    return result


def page_count_hint(detail):
    match = re.search(r'(\d+)/(\d+) pages with text', detail or '')
    return int(match[2]) if match else None


def reconcile(db, index, library, originals):
    records = read_index(index)
    analyses = read_library(library)
    library_pages = read_library_pages(library)
    imported = pages_imported = 0
    originals = originals.resolve()
    with db:
      for record in records:
        match = FAXBACK.fullmatch(PurePosixPath(record['path']).name)
        if not match:
            continue
        number, fmt = int(match[1]), match[2].lower()
        identifier = f'faxback:{number:05d}'
        detail = (analyses.get(record['sha256']) or [{}])[0]
        pages = page_count_hint(detail.get('detail')) if fmt == 'pdf' else None
        title = record['display_title']
        dtypes = json.loads(record['dates_json'] or '[]')
        local = (originals / record['path']).resolve()
        if not local.is_relative_to(originals):
            raise ValueError('index path is outside the mirror: ' + record['path'])
        size = local.stat().st_size if local.is_file() else 0
        existing = db.execute('SELECT sha256, format FROM document WHERE id=?',
                              (identifier,)).fetchone()
        if existing and existing[0] != record['sha256']:
            raise SourceIdentityError(
                f'{identifier} is bound to source {existing[0]}, index now supplies '
                f'{record["sha256"]}; reconcile refuses to rebind completed derivatives')
        if existing and existing[1] != fmt:
            raise SourceIdentityError(
                f'{identifier} changed source format from {existing[1]} to {fmt}')
        if existing:
            db.execute("""
                UPDATE document SET archive_path=?, source_url=?, catalog_title=?,
                    document_type=?, catalog_numbers=?, hardware_models=?, software_products=?
                WHERE id=?
            """, (record['path'], record['url'], title,
                  document_type(number, title, record['subject_candidate']),
                  json.dumps(record['catalogs'], sort_keys=True),
                  json.dumps([record['product_candidate']] if record['product_candidate'] else []),
                  '[]', identifier))
        else:
            db.execute("""
                INSERT INTO document(id, archive_path, source_url, sha256, size, number,
                    format, catalog_title, publisher, page_count, document_type,
                    catalog_numbers, hardware_models, software_products)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (identifier, record['path'], record['url'], record['sha256'], size, number, fmt,
                  title, 'Tandy Corporation / Radio Shack', pages,
                  document_type(number, title, record['subject_candidate']),
                  json.dumps(record['catalogs'], sort_keys=True),
                  json.dumps([record['product_candidate']] if record['product_candidate'] else []),
                  '[]'))
            if title:
                db.execute('INSERT OR IGNORE INTO field_evidence VALUES (?,?,?,?,?)',
                           (identifier, 'catalog_title', title, 'archive-title-index',
                            'Private title index; not necessarily printed wording.'))
            if dtypes:
                db.execute('INSERT OR IGNORE INTO field_evidence VALUES (?,?,?,?,?)',
                           (identifier, 'date_candidate', json.dumps(dtypes), 'body-heuristic',
                            'Candidate date lines require review.'))
            if record['stated_number'] is not None and record['identity_state'] == 'body-conflict':
                db.execute('UPDATE document SET uncertainties=? WHERE id=?',
                           (json.dumps([f"body states document {record['stated_number']}"]), identifier))
        imported += 1
        if pages and pages > 0 and library_pages.get(record['sha256']):
            rows = sorted(library_pages[record['sha256']].items())
            for page_number, body in rows:
                db.execute("""
                    INSERT OR IGNORE INTO page(document_id, page_number, source_sha256, kind,
                        char_count, embedded_text, embedded_sha256, embedded_method)
                    VALUES (?,?,?,?,?,?,?,?)
                """, (identifier, page_number, record['sha256'], 'text', len(body.strip()),
                      body, digest_bytes(body.encode('utf-8')),
                      'pypdf-6.21.4/general-archive-index'))
            pages_imported += len(rows)
    refresh_all_document_text_states(db)
    refresh_all_document_review_states(db)
    refresh_all_ocr_states(db)
    with db:
        db.execute("INSERT OR REPLACE INTO configuration VALUES ('baseline_utc',?)", (utc(),))
        db.execute("INSERT OR REPLACE INTO configuration VALUES ('source_index',?)",
                   (str(index),))
    refresh_fts(db)
    return {'documents': imported, 'embedded_pages_imported': pages_imported}


def refresh_fts(db):
    with db:
        db.execute('DELETE FROM page_text')
    rows = db.execute("""
        SELECT d.id, d.number, p.page_number,
               COALESCE(NULLIF(p.embedded_text, ''), '') AS embedded, p.char_count,
               d.sha256, d.page_count
        FROM page AS p JOIN document AS d ON d.id=p.document_id
        WHERE p.source_sha256=d.sha256 ORDER BY d.number, p.page_number
    """).fetchall()
    reviewed_cache = {}
    with db:
        for doc_id, number, page_number, embedded, chars, source_sha256, expected in rows:
            corrected = db.execute("""
                SELECT body FROM transcription WHERE document_id=? AND page_number=?
                  AND edition='corrected' AND source_sha256=(
                    SELECT sha256 FROM document WHERE id=?)
            """, (doc_id, page_number, doc_id)).fetchone()
            source = db.execute("""
                SELECT body FROM transcription WHERE document_id=? AND page_number=?
                  AND edition='source' AND source_sha256=(
                    SELECT sha256 FROM document WHERE id=?)
            """, (doc_id, page_number, doc_id)).fetchone()
            ocr = db.execute("""
                SELECT normalized_text FROM ocr_page WHERE document_id=? AND page_number=?
                  AND source_sha256=(SELECT sha256 FROM document WHERE id=?)
                  AND %s
                ORDER BY rowid DESC LIMIT 1
            """ % sql_usable(), (doc_id, page_number, doc_id)).fetchone()
            body, method = '', None
            reviewed_correction = False
            if corrected and has_usable_text(corrected[0]):
                if doc_id not in reviewed_cache:
                    reviewed_cache[doc_id] = reviewed_pages_for(
                        db, doc_id, source_sha256, expected)
                reviewed_correction = page_number in reviewed_cache[doc_id]
            if reviewed_correction:
                body, method = corrected[0], 'reviewed-correction'
            elif source and has_usable_text(source[0]):
                body, method = source[0], 'source-text'
            elif embedded and chars >= 20:
                body, method = embedded, 'embedded-text'
            elif ocr and has_usable_text(ocr[0]):
                body, method = ocr[0], 'raw-ocr'
            title = db.execute('SELECT COALESCE(printed_title, catalog_title) FROM document WHERE id=?',
                               (doc_id,)).fetchone()[0] or ''
            db.execute('INSERT INTO page_text (document_id, page_number, number, title, source, body) '
                       'VALUES (?,?,?,?,?,?)',
                       (doc_id, page_number, number, title, method or 'none', normalize_text(body)))


def text_state_for(db, document_id):
    document = db.execute('SELECT sha256, page_count FROM document WHERE id=?',
                          (document_id,)).fetchone()
    if not document:
        return 'none'
    source_sha256, expected = document
    rows = db.execute('SELECT page_number, kind FROM page WHERE document_id=? AND source_sha256=?',
                      (document_id, source_sha256)).fetchall()
    if not rows:
        return 'none'
    numbers = {page_number for page_number, _ in rows}
    exact_range = (isinstance(expected, int) and expected > 0
                   and numbers == set(range(1, expected + 1)))
    if exact_range and all(kind in ('text', 'mixed', 'blank') for _, kind in rows):
        return 'complete'
    if any(kind in ('text', 'mixed', 'failed') for _, kind in rows):
        return 'partial'
    return 'none'


def refresh_document_text_state(db, document_id):
    state = text_state_for(db, document_id)
    with db:
        db.execute('UPDATE document SET text_state=? WHERE id=?', (state, document_id))


def refresh_all_document_text_states(db):
    states = [(text_state_for(db, document_id), document_id)
              for (document_id,) in db.execute('SELECT id FROM document')]
    with db:
        db.executemany('UPDATE document SET text_state=? WHERE id=?', states)


def review_state_for(db, document_id):
    document = db.execute('SELECT sha256, page_count FROM document WHERE id=?',
                          (document_id,)).fetchone()
    if not document:
        return 'unreviewed'
    source_sha256, expected = document
    reviewed = reviewed_pages_for(db, document_id, source_sha256, expected)
    if not reviewed:
        return 'unreviewed'
    if isinstance(expected, int) and expected > 0 and reviewed == set(range(1, expected + 1)):
        return 'human-reviewed'
    return 'partially-reviewed'


def reviewed_pages_for(db, document_id, source_sha256, expected):
    rows = db.execute("""
        SELECT t.page_number, t.body, t.reviewer, t.reviewed_utc, t.notes, p.kind
        FROM transcription AS t JOIN page AS p
          ON p.document_id=t.document_id AND p.page_number=t.page_number
         AND p.source_sha256=t.source_sha256
        WHERE t.document_id=? AND t.edition='corrected' AND t.source_sha256=?
    """, (document_id, source_sha256)).fetchall()
    reviewed = set()
    for page_number, body, reviewer, reviewed_utc, notes, kind in rows:
        if isinstance(expected, int) and not 1 <= page_number <= expected:
            continue
        if not (reviewer or '').strip() or (reviewer or '').strip().casefold() in {
                'unreviewed', 'unknown', 'none', 'n/a'}:
            continue
        if not (reviewed_utc or '').strip():
            continue
        if has_usable_text(body):
            reviewed.add(page_number)
        elif kind == 'blank' and notes and 'blank' in notes.casefold():
            # A reviewed blank page is a documented disposition, not an empty correction.
            reviewed.add(page_number)
    return reviewed


def refresh_document_review_state(db, document_id):
    state = review_state_for(db, document_id)
    with db:
        db.execute('UPDATE document SET review_state=? WHERE id=?', (state, document_id))


def refresh_all_document_review_states(db):
    states = [(review_state_for(db, document_id), document_id)
              for (document_id,) in db.execute('SELECT id FROM document')]
    with db:
        db.executemany('UPDATE document SET review_state=? WHERE id=?', states)


# ---------------------------------------------------------------------------
# Native text extraction


def profile_id(config):
    return digest_bytes(json.dumps(config, sort_keys=True).encode('utf-8'))


def verify_source(root, document):
    root = root.resolve()
    path = (root / document['archive_path']).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError('source file is missing or outside the mirror')
    if document['size'] and path.stat().st_size != document['size']:
        raise ValueError('source size differs from the catalog receipt')
    if digest_file(path) != document['sha256']:
        raise ValueError('source bytes differ from the catalog receipt')
    return path


def extract_text(db, documents, root, limit=None, numbers=()):
    try:
        import pymupdf
    except ImportError as error:  # pragma: no cover - environment guard
        raise SystemExit('PyMuPDF is required for PDF extraction: ' + str(error))
    config = {'engine': 'pymupdf', 'version': pymupdf.VersionBind,
              'encoding': 'cp437', 'pdf-mode': 'get_text(text)'}
    profile = profile_id(config)
    with db:
        db.execute('INSERT OR REPLACE INTO configuration VALUES (?,?)',
                   ('extract_profile', json.dumps(config, sort_keys=True)))
    counts = dict(documents=0, partial=0, pages=0, texts=0, images=0, mixed=0,
                  blank=0, incomplete=0, failed=0, skipped=0)
    query = 'SELECT * FROM document WHERE format IN (\'txt\',\'pdf\') ORDER BY number'
    for document in db.execute(query).fetchall():
        row = dict(zip([column[0] for column in db.execute('SELECT * FROM document LIMIT 0').description],
                       document))
        if numbers and row['number'] not in numbers:
            continue
        if limit is not None and counts['documents'] >= limit:
            break
        try:
            path = verify_source(root, row)
        except (OSError, ValueError) as error:
            receipt(db, f'{row["id"]}:extract', 'failed', 'document-catalog', profile,
                    row['id'], detail=str(error))
            counts['failed'] += 1
            continue
        with db:
            db.execute('UPDATE document SET size=? WHERE id=?', (path.stat().st_size, row['id']))
        unit = f'{row["id"]}:extract:{profile}'
        previous = db.execute('SELECT status, source_sha256 FROM receipt WHERE unit=?',
                              (unit,)).fetchone()
        if receipt_is_current(previous, row['sha256']):
            update_ocr_state(db, row['id'])
            counts['skipped'] += 1
            continue
        try:
            if row['format'] == 'txt':
                pages, failed_pages = extract_txt(db, path, row, profile, counts)
            else:
                pages, failed_pages = extract_pdf(db, path, row, profile, counts)
        except Exception as error:  # noqa: BLE001 - recorded per document
            receipt(db, unit, 'failed', 'document-catalog', profile, row['id'], detail=str(error))
            counts['failed'] += 1
            continue
        with db:
            db.execute('UPDATE document SET page_count=?, text_method=? WHERE id=?',
                       (pages, config['engine'], row['id']))
        refresh_document_text_state(db, row['id'])
        refresh_document_review_state(db, row['id'])
        update_ocr_state(db, row['id'])
        if failed_pages:
            receipt(db, unit, 'partial', 'document-catalog', profile, row['id'],
                    detail=json.dumps({'pages': pages, 'failed_pages': failed_pages}))
            counts['partial'] += 1
        else:
            receipt(db, unit, 'complete', 'document-catalog', profile, row['id'],
                    detail=json.dumps({'pages': pages}))
            counts['documents'] += 1
    refresh_fts(db)
    return counts


def extract_txt(db, path, document, profile, counts):
    data = path.read_bytes()
    text = data.decode('cp437', errors='replace')
    pages = text.split('\f')
    title = printed_header(text)
    with db:
        db.execute('DELETE FROM page WHERE document_id=?', (document['id'],))
        for page_number, body in enumerate(pages, start=1):
            normalized = normalize_text(body)
            chars = len(normalized.strip())
            db.execute("""
                INSERT INTO page(document_id, page_number, source_sha256, kind, char_count,
                    embedded_text, embedded_sha256, embedded_method)
                VALUES (?,?,?,?,?,?,?,?)
            """, (document['id'], page_number, document['sha256'],
                  'text' if chars else 'blank', chars,
                  normalized, digest_bytes(normalized.encode('utf-8')), 'cp437-native-text'))
            counts['pages'] += 1
            counts['texts'] += 1
        if title:
            db.execute('UPDATE document SET printed_title=? WHERE id=?', (title, document['id']))
            db.execute('INSERT OR IGNORE INTO field_evidence VALUES (?,?,?,?,?)',
                       (document['id'], 'printed_title', title, 'document-first-line',
                        'Transcribed from the original digital text; formatting preserved.'))
        db.execute('UPDATE document SET ocr_state=? WHERE id=?', ('not-required', document['id']))
    return len(pages), 0


def extract_pdf(db, path, document, profile, counts):
    import pymupdf
    pdf = pymupdf.open(path)
    results = []
    try:
        for index, page in enumerate(pdf):
            try:
                text = page.get_text('text') or ''
                images = len(page.get_images(full=True))
                normalized = normalize_text(text)
                chars = len(normalized.strip())
                kind = classify_page(chars, images)
                results.append((index + 1, kind, page.rect.width, page.rect.height,
                                images, normalized, chars))
            except Exception:  # noqa: BLE001 - page-level failure is recorded
                results.append((index + 1, 'failed', page.rect.width, page.rect.height, 0, '', 0))
    finally:
        pdf.close()
    with db:
        db.execute('DELETE FROM page WHERE document_id=?', (document['id'],))
        for page_number, kind, width, height, images, text, chars in results:
            db.execute("""
                INSERT INTO page(document_id, page_number, source_sha256, kind, width, height,
                    image_count, char_count, embedded_text, embedded_sha256, embedded_method)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """, (document['id'], page_number, document['sha256'], kind, width, height,
                  images, chars,
                  text or None, digest_bytes(text.encode('utf-8')) if text else None,
                  'pymupdf-embedded-text' if text else None))
            counts['pages'] += 1
            key = {'text': 'texts', 'mixed': 'mixed', 'image-only': 'images',
                   'blank': 'blank', 'incomplete': 'incomplete', 'failed': 'failed'}[kind]
            counts[key] += 1
        db.execute('UPDATE document SET page_count=? WHERE id=?', (len(results), document['id']))
    update_ocr_state(db, document['id'])
    failed_pages = sum(1 for row in results if row[1] == 'failed')
    # A zero-page PDF cannot be a complete extraction receipt.
    return len(results), failed_pages or (0 if results else 1)


# ---------------------------------------------------------------------------
# Local OCR


def windows_ocr_profile(pixels, language, worker):
    return {'engine': 'Windows.Media.Ocr', 'engine_version': None,
            'windows_build': platform.version(), 'language': language,
            'renderer': 'pymupdf', 'pixels': pixels, 'grayscale': True,
            'worker_sha256': digest_file(worker), 'confidence': None}


def render_page(pdf, page_number, output, pixels):
    import pymupdf
    page = pdf.load_page(page_number - 1)
    long_edge = max(page.rect.width, page.rect.height) or 1
    zoom = pixels / long_edge
    matrix = pymupdf.Matrix(zoom, zoom)
    pixmap = page.get_pixmap(matrix=matrix, colorspace=pymupdf.csGRAY, alpha=False)
    pixmap.save(output)


def run_windows_ocr(directory, worker, language):
    result = subprocess.run(
        ['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'RemoteSigned',
         '-File', str(worker), '-Directory', str(directory), '-Language', language],
        capture_output=True, encoding='utf-8', errors='replace', timeout=180, check=False)
    if result.returncode and not result.stdout.strip():
        raise RuntimeError(f'Windows OCR worker failed before producing a page ({result.returncode})')
    rows = []
    for line in result.stdout.splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def take_ocr_batch(candidates, attempted, max_pages, size=8):
    """Take only pages the caller's budget still permits; queued pages count."""
    capacity = max(0, max_pages - attempted)
    return [candidates.pop(0) for _ in range(min(size, capacity, len(candidates)))]


def ocr(db, root, raster_root, numbers=(), minimum=0, max_pages=100,
        pixels=2000, language='en-US', retry_empty=False):
    import pymupdf
    worker = Path(__file__).with_name('faxback_winocr.ps1').resolve()
    config = windows_ocr_profile(pixels, language, worker)
    profile = profile_id(config)
    with db:
        db.execute('INSERT OR REPLACE INTO configuration VALUES (?,?)',
                   ('ocr_profile:' + profile, json.dumps(config, sort_keys=True)))
    candidates = []
    query = """
        SELECT d.*, p.page_number, p.kind FROM document AS d JOIN page AS p
          ON p.document_id=d.id
        WHERE d.format='pdf' AND p.source_sha256=d.sha256
          AND p.kind IN ('image-only','incomplete','mixed')
    """
    parameters = []
    if numbers:
        query += ' AND d.number IN (%s)' % ','.join('?' for _ in numbers)
        parameters.extend(numbers)
    else:
        query += ' AND d.number >= ?'
        parameters.append(minimum)
    query += ' ORDER BY CASE d.number WHEN 4347 THEN 0 WHEN 5390 THEN 1 ELSE 2 END, d.number, p.page_number'
    columns = [column[0] for column in db.execute('SELECT * FROM document LIMIT 0').description]
    for row in db.execute(query, parameters):
        document = dict(zip(columns, row[:len(columns)]))
        page_number = row[len(columns)]
        done = db.execute("""SELECT 1 FROM ocr_page WHERE document_id=? AND page_number=?
                               AND profile=? AND source_sha256=? """
                          f"AND {sql_usable()}",
                          (document['id'], page_number, profile, document['sha256'])).fetchone()
        if not done and not (not retry_empty and ocr_empty_attempted(
                db, document['id'], page_number, profile)):
            candidates.append((document, page_number))
    counts = dict(documents=0, pages_attempted=0, pages_recognized=0,
                  pages_empty=0, failures=0)
    attempted_docs = set()
    while candidates and counts['pages_attempted'] < max_pages:
        batch = take_ocr_batch(candidates, counts['pages_attempted'], max_pages)
        counts['pages_attempted'] += len(batch)
        by_document = {}
        for document, page_number in batch:
            by_document.setdefault(document['id'], (document, []))[1].append(page_number)
        for doc_id, (document, page_numbers) in by_document.items():
            try:
                path = verify_source(root, document)
            except (OSError, ValueError) as error:
                receipt(db, f'{doc_id}:ocr', 'failed', 'document-catalog', profile,
                        doc_id, detail=str(error))
                counts['failures'] += 1
                continue
            target = raster_root / f'{document["number"]:05d}'
            target.mkdir(parents=True, exist_ok=True)
            try:
                pdf = pymupdf.open(path)
            except Exception as error:  # noqa: BLE001 - unreadable source is resumable
                receipt(db, f'{doc_id}:ocr', 'failed', 'document-catalog', profile,
                        doc_id, detail=str(error))
                counts['failures'] += 1
                continue
            try:
                with TemporaryDirectory(prefix='ocr-', dir=target) as scratch:
                    directory = Path(scratch)
                    rendered_pages = set()
                    for page_number in page_numbers:
                        try:
                            render_page(pdf, page_number, directory / f'{page_number}.png', pixels)
                            rendered_pages.add(page_number)
                        except Exception as error:  # noqa: BLE001
                            receipt(db, ocr_page_unit(doc_id, page_number, profile), 'failed',
                                    'document-catalog', profile, doc_id, page_number, str(error))
                            counts['failures'] += 1
                    if not any(directory.iterdir()):
                        continue
                    try:
                        rows = run_windows_ocr(directory, worker, language)
                    except Exception as error:  # noqa: BLE001 - worker failure is resumable
                        for page_number in sorted(rendered_pages):
                            receipt(db, ocr_page_unit(doc_id, page_number, profile), 'failed',
                                    'document-catalog', profile, doc_id, page_number, str(error))
                            counts['failures'] += 1
                        update_ocr_state(db, doc_id)
                        continue
                    returned = set()
                    for row in rows:
                        page_number = int(row['name'])
                        if page_number not in page_numbers or page_number in returned:
                            continue
                        returned.add(page_number)
                        raster = directory / f'{page_number}.png'
                        raster_bytes = raster.read_bytes()
                        raw = '\n'.join(row['lines'])
                        normalized = normalize_text(raw)
                        with db:
                            db.execute("""
                                INSERT OR REPLACE INTO ocr_page(document_id, page_number,
                                    profile, source_sha256, raster_sha256, language, engine,
                                    engine_version, raw_text, normalized_text)
                                VALUES (?,?,?,?,?,?,?,?,?,?)
                            """, (doc_id, page_number, profile, document['sha256'],
                                  digest_bytes(raster_bytes), row['language'],
                                  'Windows.Media.Ocr', None, raw, normalized))
                        if has_usable_text(normalized):
                            receipt(db, ocr_page_unit(doc_id, page_number, profile), 'recognized',
                                    'document-catalog', profile, doc_id, page_number)
                            counts['pages_recognized'] += 1
                        else:
                            receipt(db, ocr_page_unit(doc_id, page_number, profile), 'empty-output',
                                    'document-catalog', profile, doc_id, page_number,
                                    'worker returned no usable text')
                            counts['pages_empty'] += 1
                        attempted_docs.add(doc_id)
                    for page_number in sorted(rendered_pages - returned):
                        receipt(db, ocr_page_unit(doc_id, page_number, profile), 'empty-output',
                                'document-catalog', profile, doc_id, page_number,
                                'worker returned no row for the rendered page')
                        counts['pages_empty'] += 1
                        attempted_docs.add(doc_id)
                    update_ocr_state(db, doc_id)
            finally:
                pdf.close()
    counts['documents'] = len(attempted_docs)
    for doc_id in attempted_docs:
        update_ocr_state(db, doc_id)
    refresh_fts(db)
    return counts | {'profile': profile, 'config': config}


def update_ocr_state(db, document_id):
    document = db.execute('SELECT sha256, page_count FROM document WHERE id=?',
                          (document_id,)).fetchone()
    if not document:
        return
    source_sha256, expected = document
    pages = {row[0] for row in db.execute(
        "SELECT page_number FROM page WHERE document_id=? AND source_sha256=?",
        (document_id, source_sha256))}
    required = {row[0] for row in db.execute(
        "SELECT page_number FROM page WHERE document_id=? AND source_sha256=? "
        "AND kind IN ('image-only','incomplete','mixed')",
        (document_id, source_sha256))}
    failed = {row[0] for row in db.execute(
        "SELECT page_number FROM page WHERE document_id=? AND source_sha256=? "
        "AND kind='failed'",
        (document_id, source_sha256))}
    done = {row[0] for row in db.execute(
        "SELECT page_number FROM ocr_page WHERE document_id=? AND source_sha256=? "
        f"AND {sql_usable()}",
        (document_id, source_sha256))}
    enumeration_exact = (isinstance(expected, int) and expected > 0
                         and pages == set(range(1, expected + 1)))
    if not enumeration_exact or failed:
        state = 'unknown'
    elif not required:
        state = 'not-required'
    elif required <= done:
        state = 'complete'
    elif required & done:
        state = 'partial'
    else:
        state = 'none'
    with db:
        db.execute('UPDATE document SET ocr_state=? WHERE id=?', (state, document_id))


def refresh_all_ocr_states(db):
    for (document_id,) in db.execute('SELECT id FROM document'):
        update_ocr_state(db, document_id)


# ---------------------------------------------------------------------------
# Coverage, query and export


def coverage(db):
    documents = db.execute('SELECT count(*) FROM document').fetchone()[0]
    pages = db.execute('SELECT count(*) FROM page').fetchone()[0]
    kinds = dict(db.execute('SELECT kind, count(*) FROM page GROUP BY kind'))
    text_states = dict(db.execute('SELECT text_state, count(*) FROM document GROUP BY text_state'))
    ocr_states = dict(db.execute('SELECT ocr_state, count(*) FROM document GROUP BY ocr_state'))
    review_states = dict(db.execute('SELECT review_state, count(*) FROM document '
                                    'GROUP BY review_state'))
    formats = dict(db.execute('SELECT format, count(*) FROM document GROUP BY format'))
    embedded_pages = db.execute(
        'SELECT count(*) FROM page WHERE embedded_text IS NOT NULL AND char_count > 0').fetchone()[0]
    expected = db.execute('SELECT count(*) FROM document WHERE page_count IS NULL').fetchone()[0]
    ocr_rows = db.execute('SELECT count(*) FROM ocr_page').fetchone()[0]
    ocr_pages = db.execute(f"""SELECT count(DISTINCT o.document_id || ':' || o.page_number)
        FROM ocr_page AS o JOIN document AS d ON d.id=o.document_id
        WHERE o.source_sha256=d.sha256 AND {sql_usable('o.normalized_text')}""").fetchone()[0]
    ocr_empty = db.execute(f"""SELECT count(DISTINCT o.document_id || ':' || o.page_number)
        FROM ocr_page AS o JOIN document AS d ON d.id=o.document_id
        WHERE o.source_sha256=d.sha256 AND NOT ({sql_usable('o.normalized_text')})
        AND NOT EXISTS (SELECT 1 FROM ocr_page AS usable
            WHERE usable.document_id=o.document_id AND usable.page_number=o.page_number
            AND usable.source_sha256=d.sha256
            AND {sql_usable('usable.normalized_text')})""").fetchone()[0]
    ocr_required = db.execute("""SELECT count(*) FROM page AS p JOIN document AS d
        ON d.id=p.document_id WHERE p.source_sha256=d.sha256
        AND p.kind IN ('image-only','incomplete','mixed')""").fetchone()[0]
    ocr_required_with_text = db.execute(f"""SELECT count(DISTINCT p.document_id || ':' ||
        p.page_number) FROM page AS p
        JOIN document AS d ON d.id=p.document_id
        JOIN ocr_page AS o ON o.document_id=p.document_id AND o.page_number=p.page_number
        WHERE p.source_sha256=d.sha256 AND o.source_sha256=d.sha256
        AND p.kind IN ('image-only','incomplete','mixed')
        AND {sql_usable('o.normalized_text')}""").fetchone()[0]
    ocr_documents_required = db.execute("""SELECT count(DISTINCT p.document_id)
        FROM page AS p JOIN document AS d ON d.id=p.document_id
        WHERE p.source_sha256=d.sha256 AND p.kind IN ('image-only','incomplete','mixed')""").fetchone()[0]
    reviewed_pages = sum(
        len(reviewed_pages_for(db, document_id, source_sha256, expected))
        for document_id, source_sha256, expected in db.execute(
            'SELECT id, sha256, page_count FROM document'))
    failures = db.execute("SELECT count(*) FROM receipt WHERE status='failed'").fetchone()[0]
    partial_receipts = db.execute("SELECT count(*) FROM receipt WHERE status='partial'").fetchone()[0]
    empty_receipts = db.execute("SELECT count(*) FROM receipt WHERE status='empty-output'").fetchone()[0]
    failed_pages = db.execute("SELECT count(*) FROM page WHERE kind='failed'").fetchone()[0]
    duplicate_sources = db.execute("""
        SELECT count(*) FROM (SELECT sha256 FROM document GROUP BY sha256 HAVING count(*) > 1)
    """).fetchone()[0]
    number_conflicts = db.execute(
        "SELECT count(*) FROM document WHERE json_array_length(uncertainties) > 0").fetchone()[0]
    return {
        'generated_utc': utc(),
        'documents': documents,
        'formats': formats,
        'pages': pages,
        'page_kinds': kinds,
        'documents_with_unknown_page_count': expected,
        'pages_with_embedded_text': embedded_pages,
        'embedded_text_coverage': round(embedded_pages / pages, 4) if pages else None,
        'document_text_states': text_states,
        'document_ocr_states': ocr_states,
        'document_review_states': review_states,
        'failed_pages': failed_pages,
        'ocr_pages': ocr_pages,
        'ocr_page_identities': ocr_pages,
        'ocr_rows': ocr_rows,
        'ocr_empty_output_pages': ocr_empty,
        'ocr_required_pages': ocr_required,
        'ocr_required_pages_with_text': ocr_required_with_text,
        'ocr_documents_required': ocr_documents_required,
        'ocr_documents_complete': ocr_states.get('complete', 0),
        'failures': failures,
        'partial_receipts': partial_receipts,
        'empty_output_receipts': empty_receipts,
        'duplicate_source_groups': duplicate_sources,
        'documents_with_number_conflicts': number_conflicts,
        'reviewed_transcriptions': reviewed_pages,
        'reviewed_pages': reviewed_pages,
    }


def snapshot(catalog, output, note=None, force=False):
    """Write a consistent read-only copy so concurrent research never reads a
    catalog that is mid-update. The live catalog is opened read-only and copied
    with SQLite's backup API; the copy is validated before it is published."""
    catalog, output = catalog.resolve(), output.resolve()
    if output == catalog:
        raise SystemExit('snapshot output must differ from the live catalog')
    if output.exists() and not force:
        raise SystemExit(f'{output} exists; pass --force to replace it')
    output.parent.mkdir(parents=True, exist_ok=True)
    partial = output.with_name(output.name + '.partial')
    partial.unlink(missing_ok=True)
    source = sqlite3.connect(f'{catalog.as_uri()}?mode=ro', uri=True)
    try:
        target = sqlite3.connect(partial)
        try:
            source.backup(target)
        finally:
            target.close()
    finally:
        source.close()
    partial.replace(output)
    manifest = snapshot_manifest(output, catalog, note)
    output.with_name(output.name + '.manifest.json').write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    if manifest['integrity_check'] != 'ok':
        raise SystemExit('snapshot failed its own integrity check: '
                         + manifest['integrity_check'])
    return manifest


def snapshot_manifest(output, catalog, note=None):
    tables = ('document', 'field_evidence', 'page', 'ocr_page', 'transcription',
              'receipt', 'relation')
    db = sqlite3.connect(f'{output.as_uri()}?mode=ro', uri=True)
    try:
        integrity = db.execute('PRAGMA integrity_check').fetchone()[0]
        counts = {table: db.execute(f'SELECT count(*) FROM {table}').fetchone()[0]
                  for table in tables}
        profiles = [row[0] for row in db.execute(
            "SELECT key FROM configuration WHERE key LIKE 'ocr_profile:%' ORDER BY key")]
    finally:
        db.close()
    return {
        'schema_version': 1,
        'generated_utc': utc(),
        'source': str(catalog),
        'snapshot': str(output),
        'snapshot_sha256': digest_file(output),
        'snapshot_size': output.stat().st_size,
        'integrity_check': integrity,
        'read_only': True,
        'counts': counts,
        'ocr_profiles': profiles,
        'note': note,
    }


def search(db, query, limit):
    rows = db.execute("""
        SELECT t.number, t.page_number, t.source, t.title,
               snippet(page_text, 5, '[', ']', ' … ', 18)
        FROM page_text AS t WHERE page_text MATCH ? ORDER BY rank LIMIT ?
    """, (query, limit)).fetchall()
    for number, page, source, title, snippet in rows:
        print(f'{number:05d} p{page:<3} {source:<17} {title[:60]}')
        print('    ' + ' '.join(snippet.split()))


def export_document(db, number, output):
    document = db.execute('SELECT * FROM document WHERE number=? ORDER BY format', (number,)).fetchone()
    if not document:
        raise SystemExit(f'Document {number} is not in the catalog')
    columns = [column[0] for column in db.execute('SELECT * FROM document LIMIT 0').description]
    record = dict(zip(columns, document))
    record['field_evidence'] = [dict(zip(('field', 'value', 'provenance', 'note'), row))
                                for row in db.execute(
        'SELECT field, value, provenance, note FROM field_evidence WHERE document_id=?',
        (record['id'],))]
    record['pages'] = [dict(zip(('page_number', 'kind', 'char_count', 'embedded_text'),
                               row)) for row in db.execute(
        'SELECT page_number, kind, char_count, embedded_text FROM page WHERE document_id=? '
        'ORDER BY page_number', (record['id'],))]
    record['ocr'] = [dict(zip(('page_number', 'profile', 'raw_text'), row))
                     for row in db.execute(
        'SELECT page_number, profile, raw_text FROM ocr_page WHERE document_id=? '
        'ORDER BY page_number', (record['id'],))]
    record['transcriptions'] = [dict(zip(('page_number', 'edition', 'body', 'reviewed_utc', 'notes'), row))
                                for row in db.execute(
        'SELECT page_number, edition, body, reviewed_utc, notes FROM transcription '
        'WHERE document_id=? ORDER BY page_number, edition', (record['id'],))]
    record['relations'] = [dict(zip(('kind', 'target', 'evidence', 'note'), row))
                           for row in db.execute(
        'SELECT kind, target, evidence, note FROM relation WHERE document_id=?',
        (record['id'],))]
    text = json.dumps(record, indent=2, ensure_ascii=False)
    if output:
        output.write_text(text + '\n', encoding='utf-8')
    else:
        print(text)


def set_publication(db, number, state, note):
    with db:
        changed = db.execute('UPDATE document SET publication_state=?, notes=? WHERE number=?',
                             (state, note, number)).rowcount
    if not changed:
        raise SystemExit(f'Document {number} is not in the catalog')


def add_transcription(db, number, page_number, edition, body_path, method, reviewer, notes):
    body = normalize_text(body_path.read_text(encoding='utf-8'))
    document = db.execute('SELECT id, sha256 FROM document WHERE number=?', (number,)).fetchone()
    if not document:
        raise SystemExit(f'Document {number} is not in the catalog')
    with db:
        db.execute('INSERT OR REPLACE INTO transcription '
                   '(document_id, page_number, edition, source_sha256, body, method, reviewer, '
                   'reviewed_utc, notes) VALUES (?,?,?,?,?,?,?,?,?)',
                   (document[0], page_number, edition, document[1], body, method, reviewer,
                    utc(), notes))
    refresh_document_review_state(db, document[0])
    refresh_fts(db)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)

    reconcile_parser = commands.add_parser('reconcile')
    reconcile_parser.add_argument('catalog', type=Path)
    reconcile_parser.add_argument('--index', type=Path, required=True)
    reconcile_parser.add_argument('--library', type=Path, required=True)
    reconcile_parser.add_argument('--originals', type=Path, required=True)

    extract_parser = commands.add_parser('extract')
    extract_parser.add_argument('catalog', type=Path)
    extract_parser.add_argument('--originals', type=Path, required=True)
    extract_parser.add_argument('--numbers', type=int, nargs='*', default=[])
    extract_parser.add_argument('--limit', type=int)

    ocr_parser = commands.add_parser('ocr')
    ocr_parser.add_argument('catalog', type=Path)
    ocr_parser.add_argument('--originals', type=Path, required=True)
    ocr_parser.add_argument('--rasters', type=Path, required=True)
    ocr_parser.add_argument('--numbers', type=int, nargs='*', default=[])
    ocr_parser.add_argument('--minimum', type=int, default=0)
    ocr_parser.add_argument('--max-pages', type=int, default=100)
    ocr_parser.add_argument('--pixels', type=int, default=2000)
    ocr_parser.add_argument('--language', default='en-US')
    ocr_parser.add_argument('--retry-empty', action='store_true',
                            help='retry pages whose empty result is already recorded')

    status_parser = commands.add_parser('status')
    status_parser.add_argument('catalog', type=Path)
    status_parser.add_argument('--output', type=Path)

    snapshot_parser = commands.add_parser('snapshot')
    snapshot_parser.add_argument('catalog', type=Path)
    snapshot_parser.add_argument('output', type=Path)
    snapshot_parser.add_argument('--note', default=None)
    snapshot_parser.add_argument('--force', action='store_true')

    search_parser = commands.add_parser('search')
    search_parser.add_argument('catalog', type=Path)
    search_parser.add_argument('query')
    search_parser.add_argument('--limit', type=int, default=20)

    export_parser = commands.add_parser('export')
    export_parser.add_argument('catalog', type=Path)
    export_parser.add_argument('number', type=int)
    export_parser.add_argument('--output', type=Path)

    publish_parser = commands.add_parser('publication')
    publish_parser.add_argument('catalog', type=Path)
    publish_parser.add_argument('number', type=int)
    publish_parser.add_argument('state', choices=('private', 'eligible', 'excluded'))
    publish_parser.add_argument('--note', default=None)

    transcribe_parser = commands.add_parser('transcribe')
    transcribe_parser.add_argument('catalog', type=Path)
    transcribe_parser.add_argument('number', type=int)
    transcribe_parser.add_argument('page', type=int)
    transcribe_parser.add_argument('edition', choices=('raw', 'source', 'corrected'))
    transcribe_parser.add_argument('body', type=Path)
    transcribe_parser.add_argument('--method', required=True)
    transcribe_parser.add_argument('--reviewer', default=None)
    transcribe_parser.add_argument('--notes', default=None)

    args = parser.parse_args()
    with closing(connect(args.catalog)) as db:
        if args.command == 'reconcile':
            print(json.dumps(reconcile(db, args.index, args.library, args.originals), indent=2))
        elif args.command == 'extract':
            print(json.dumps(extract_text(db, list(db.execute('SELECT * FROM document')),
                                          args.originals, args.limit, set(args.numbers)), indent=2))
        elif args.command == 'ocr':
            print(json.dumps(ocr(db, args.originals, args.rasters, set(args.numbers),
                                 args.minimum, args.max_pages, args.pixels, args.language,
                                 args.retry_empty),
                             indent=2))
        elif args.command == 'snapshot':
            print(json.dumps(snapshot(args.catalog, args.output, args.note, args.force),
                             indent=2))
        elif args.command == 'status':
            report = json.dumps(coverage(db), indent=2)
            if args.output:
                args.output.write_text(report + '\n', encoding='utf-8')
            print(report)
        elif args.command == 'search':
            search(db, args.query, args.limit)
        elif args.command == 'export':
            export_document(db, args.number, args.output)
        elif args.command == 'publication':
            set_publication(db, args.number, args.state, args.note)
        elif args.command == 'transcribe':
            add_transcription(db, args.number, args.page, args.edition, args.body,
                              args.method, args.reviewer, args.notes)


if __name__ == '__main__':
    main()
