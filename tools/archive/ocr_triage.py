"""Classify difficult catalog pages so recognition effort follows evidence.

The triage reads a private document catalog and, optionally, the original PDFs
on disk. It does not write to the catalog and does not recognize anything; it
groups pages that need a human decision, a different render scale or a
resolution limit recorded as such. Catalog-only classification needs no PDF
library, so it also works on a read-only snapshot.
"""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

if __package__:
    from .document_catalog import sql_usable
else:
    from document_catalog import sql_usable

SCHEMA_VERSION = 1
LOW_SOURCE_DPI = 150
DENSE_NUMERIC_LINE_RATIO = 0.5
FRAGMENTED_MEAN_LINE_CHARS = 12
OCR_PAGE_KINDS = ('image-only', 'incomplete', 'mixed')
DIAGRAM = ('view', 'assy', 'assembly', 'layout', 'exploded', 'diagram', 'schematic')
FLAG_ACTIONS = {
    'rotated-page': 'review-orientation',
    'content-rotation-suspected': 'review-orientation',
    'low-resolution-source': 'source-resolution-limit',
    'mixed-text-and-graphic': 'review-artwork-regions',
    'technical-diagram': 'manual-inspection',
    'empty-ocr': 'try-higher-resolution',
    'dense-table': 'try-higher-resolution',
    'fragmented-recognition': 'try-higher-resolution',
}
ACTION_PRIORITY = ('source-resolution-limit', 'manual-inspection', 'review-orientation',
                   'try-higher-resolution', 'review-artwork-regions')


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def text_profile(text):
    """Line shape of recognized text: dense numeric tables look different from prose."""
    lines = [line.strip() for line in (text or '').splitlines() if line.strip()]
    if not lines:
        return {'line_count': 0, 'numeric_line_ratio': 0.0, 'mean_line_chars': 0.0,
                'char_count': 0}
    numeric = 0
    for line in lines:
        tokens = [token for token in line.replace('|', ' ').split() if token]
        numbers = sum(1 for token in tokens if any(ch.isdigit() for ch in token))
        if tokens and numbers >= max(2, len(tokens) // 2):
            numeric += 1
    return {
        'line_count': len(lines),
        'numeric_line_ratio': round(numeric / len(lines), 4),
        'mean_line_chars': round(sum(len(line) for line in lines) / len(lines), 2),
        'char_count': sum(len(line) for line in lines),
    }


def aspect_rotated(page_width, page_height, image_width, image_height):
    """True when the embedded image is roughly the page rotated by a quarter turn."""
    if not all((page_width, page_height, image_width, image_height)):
        return False
    if (page_width > page_height) == (image_width > image_height):
        return False
    # Compare the image aspect with the page aspect a quarter turn away.
    product = (image_width / image_height) * (page_width / page_height)
    return abs(1 - product) < 0.35


def classify(features):
    """Return review flags from measured features; unprobed geometry adds nothing."""
    flags = []
    rotation = features.get('rotation_degrees')
    if rotation is not None and rotation % 360:
        flags.append('rotated-page')
    if features.get('content_rotation_suspected'):
        flags.append('content-rotation-suspected')
    source_dpi = features.get('source_dpi')
    if source_dpi is not None and source_dpi < LOW_SOURCE_DPI:
        flags.append('low-resolution-source')
    if features.get('kind') == 'mixed':
        flags.append('mixed-text-and-graphic')
    if features.get('diagram_title'):
        flags.append('technical-diagram')
    text = features.get('ocr') or {}
    if features.get('ocr_attempted') and not text.get('char_count'):
        flags.append('empty-ocr')
    if (text.get('line_count', 0) >= 8
            and text.get('numeric_line_ratio', 0) >= DENSE_NUMERIC_LINE_RATIO):
        flags.append('dense-table')
    # Short lines on an otherwise almost empty page suggest lost or split text;
    # a parts view of callout labels is expected to look similar, so the flag is
    # a review prompt, not a finding.
    if (text.get('line_count', 0) >= 5
            and text.get('mean_line_chars', 0) < FRAGMENTED_MEAN_LINE_CHARS
            and text.get('char_count', 0) <= 200):
        flags.append('fragmented-recognition')
    return flags


def recommended_action(flags):
    actions = {FLAG_ACTIONS[flag] for flag in flags if flag in FLAG_ACTIONS}
    for action in ACTION_PRIORITY:
        if action in actions:
            return action
    return 'none'


def probe_page(pdf, page_number):
    """Read rotation and embedded-image geometry. Bounded: one page, no rendering."""
    page = pdf.load_page(page_number - 1)
    rotation = int(page.rotation or 0) % 360
    images = page.get_image_info()
    source_dpi = None
    suspected = False
    for item in images:
        width = item.get('width') or 0
        height = item.get('height') or 0
        bbox = item.get('bbox') or (0, 0, 0, 0)
        width_points = (bbox[2] - bbox[0]) or page.rect.width
        if width and width_points > 0:
            dpi = width / (width_points / 72.0)
            source_dpi = max(source_dpi or 0.0, round(dpi, 2))
        if aspect_rotated(page.rect.width, page.rect.height, width, height):
            suspected = True
    return {'rotation_degrees': rotation, 'source_dpi': source_dpi,
            'content_rotation_suspected': suspected}


def candidates(db, numbers=(), limit=None):
    query = f"""
        SELECT d.id, d.number, COALESCE(d.printed_title, d.catalog_title) AS title,
               d.archive_path, d.sha256, p.page_number, p.kind, p.char_count,
               p.image_count, p.width, p.height
        FROM page AS p JOIN document AS d ON d.id=p.document_id
        WHERE p.source_sha256=d.sha256
          AND p.kind IN ({','.join('?' for _ in OCR_PAGE_KINDS)})
    """
    parameters = list(OCR_PAGE_KINDS)
    if numbers:
        query += ' AND d.number IN (%s)' % ','.join('?' for _ in numbers)
        parameters.extend(sorted(numbers))
    query += ' ORDER BY d.number, p.page_number'
    if limit is not None:
        query += ' LIMIT ?'
        parameters.append(limit)
    columns = ('document_id', 'number', 'title', 'archive_path', 'source_sha256',
               'page_number', 'kind', 'char_count', 'image_count', 'width', 'height')
    return [dict(zip(columns, row)) for row in db.execute(query, parameters)]


def recognized_text(db, document_id, page_number, source_sha256, profile_hint=True):
    """Best usable recognized text for the page, newest row first."""
    rows = db.execute(
        f"""SELECT normalized_text FROM ocr_page
            WHERE document_id=? AND page_number=? AND source_sha256=? AND {sql_usable()}
            ORDER BY rowid DESC""",
        (document_id, page_number, source_sha256)).fetchall()
    del profile_hint
    return rows[0][0] if rows else ''


def ocr_attempted(db, document_id, page_number, source_sha256):
    row = db.execute(
        """SELECT 1 FROM receipt WHERE document_id=? AND page_number=?
           AND source_sha256=? AND status IN ('recognized','empty-output') LIMIT 1""",
        (document_id, page_number, source_sha256)).fetchone()
    return bool(row)


def title_is_diagram(title):
    text = (title or '').lower()
    return any(word in text for word in DIAGRAM)


def probe_pages(rows, originals, probe_limit, probes):
    """Measure page geometry within a page budget, caching by document and page.

    A document can contribute several candidate pages, and its pages differ in
    rotation and source resolution, so geometry is keyed by both identities. A
    page the budget did not reach stays absent and a page whose source could not
    be read is recorded as failed; neither borrows another page's measurements.
    """
    if originals is None or probe_limit <= 0:
        return
    import pymupdf
    root = Path(originals).resolve()
    budget = probe_limit
    pdf, open_document = None, None
    try:
        for row in rows:
            if budget <= 0:
                break
            key = (row['document_id'], row['page_number'])
            if key in probes:
                continue
            if open_document != row['document_id']:
                if pdf is not None:
                    pdf.close()
                pdf, open_document = None, row['document_id']
                try:
                    pdf = pymupdf.open(root / row['archive_path'])
                except Exception:  # noqa: BLE001 - unreadable source is reported, not fatal
                    pdf = None
            budget -= 1
            if pdf is None:
                probes[key] = None
                continue
            try:
                probes[key] = probe_page(pdf, row['page_number'])
            except Exception:  # noqa: BLE001
                probes[key] = None
    finally:
        if pdf is not None:
            pdf.close()


def triage(db, originals=None, numbers=(), limit=None, probe_limit=0):
    """Classify OCR-required pages without modifying the catalog."""
    rows = candidates(db, numbers, limit)
    probes = {}
    probe_pages(rows, originals, max(0, probe_limit), probes)
    pages, counts = [], {}
    for row in rows:
        text = recognized_text(db, row['document_id'], row['page_number'],
                               row['source_sha256'])
        features = {
            'kind': row['kind'],
            'diagram_title': title_is_diagram(row['title']),
            'ocr_attempted': ocr_attempted(db, row['document_id'], row['page_number'],
                                           row['source_sha256']),
            'ocr': text_profile(text),
        }
        key = (row['document_id'], row['page_number'])
        probe = probes.get(key)
        geometry = 'unprobed'
        if key in probes and probe is None:
            geometry = 'probe-failed'
        if probe is not None:
            features.update(probe)
            geometry = 'probed'
        flags = classify(features)
        entry = {
            'number': row['number'],
            'document_id': row['document_id'],
            'title': row['title'],
            'page_number': row['page_number'],
            'kind': row['kind'],
            'geometry': geometry,
            'flags': flags,
            'action': recommended_action(flags),
            'ocr': features['ocr'],
            'evidence': [f'page kind {row["kind"]}',
                         f'{row["image_count"]} embedded image(s)',
                         f'{features["ocr"]["char_count"]} recognized characters'],
        }
        if probe is not None:
            entry['rotation_degrees'] = probe['rotation_degrees']
            entry['source_dpi'] = probe['source_dpi']
            entry['content_rotation_suspected'] = probe['content_rotation_suspected']
            entry['evidence'].append(
                f'rotation {probe["rotation_degrees"]} degrees; source image '
                f'{probe["source_dpi"]} dpi')
        pages.append(entry)
        counts[entry['action']] = counts.get(entry['action'], 0) + 1
    flag_counts = {}
    for entry in pages:
        for flag in entry['flags']:
            flag_counts[flag] = flag_counts.get(flag, 0) + 1
    return {
        'schema_version': SCHEMA_VERSION,
        'generated_utc': utc(),
        'criteria': {
            'page_kinds': list(OCR_PAGE_KINDS),
            'low_source_dpi': LOW_SOURCE_DPI,
            'dense_numeric_line_ratio': DENSE_NUMERIC_LINE_RATIO,
            'fragmented_mean_line_chars': FRAGMENTED_MEAN_LINE_CHARS,
            'action_priority': list(ACTION_PRIORITY),
            'note': 'Flags describe measured page features, not confirmed causes. '
                    'A recommended action is a hypothesis to test, not a result.',
        },
        'pages_examined': len(pages),
        'pages_probed': sum(1 for value in probes.values() if value is not None),
        'pages_probe_failed': sum(1 for value in probes.values() if value is None),
        'pages_unprobed': sum(1 for page in pages if page['geometry'] == 'unprobed'),
        'action_counts': dict(sorted(counts.items())),
        'flag_counts': dict(sorted(flag_counts.items())),
        'pages': pages,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('--originals', type=Path)
    parser.add_argument('--numbers', type=int, nargs='*', default=[])
    parser.add_argument('--limit', type=int)
    parser.add_argument('--probe', type=int, default=0,
                        help='pages to measure for rotation and source-resolution evidence')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    with closing(sqlite3.connect(f'{args.catalog.resolve().as_uri()}?mode=ro', uri=True)) as db:
        report = triage(db, args.originals, set(args.numbers), args.limit, args.probe)
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(text + '\n', encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
