"""Build a searchable, evidence-linked research lead index from a document catalog.

The index names documents and pages that mention a research topic. It does not
publish document text: each lead records its locator, the text method that
matched, and whether the evidence still needs original-page verification, so
unreviewed OCR is never presented as technical documentation.
"""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3

SCHEMA_VERSION = 1
EVIDENCE_RANK = {'reviewed-correction': 0, 'source-text': 1, 'embedded-text': 2,
                 'raw-ocr': 3}
VERIFICATION = {
    'reviewed-correction': 'human-reviewed-correction',
    'source-text': 'original-digital-text',
    'embedded-text': 'embedded-pdf-text',
    'raw-ocr': 'unreviewed-ocr',
}
TOPICS = (
    {'id': 'file-layouts-and-extensions',
     'title': 'File layouts and extensions',
     'query': '("file layout" OR "record layout" OR extension OR "file format" '
              'OR filename OR ".RES" OR ".DAT")',
     'require': r'\.(?:res|dat|exe|com|bat|hlp|acc|fig|db|col|pdm|wid)\b|file layout|'
                r'record layout|file format',
     'note': 'Named files, extensions and layout statements. File names read from '
             'unreviewed OCR need page verification before being treated as exact.'},
    {'id': 'record-structures-and-databases',
     'title': 'Record structures and database utilities',
     'query': '("record structure" OR "field name" OR "field definition" OR "data base" '
              'OR database OR "index file" OR "record number")',
     'require': r'record structure|field (?:name|definition|number)|data ?base|index file',
     'note': 'Record and field identifiers that may inform format reconstruction.'},
    {'id': 'conversion-and-repair',
     'title': 'Conversion and repair procedures',
     'query': '(convert OR converted OR conversion OR repairing OR repair OR recover '
              'OR recovery OR rebuild OR salvage)',
     'require': r'convert|conversion|repaire?d|repairing|recover|rebuild|salvage',
     'note': 'Procedures for converting, recovering or rebuilding files and disks.'},
    {'id': 'runtime-and-sdk',
     'title': 'Runtime and SDK services',
     'query': '("software development" OR "development system" OR SDK OR runtime '
              'OR programming OR interrupt OR TSR)',
     'require': r'software development|development system|\bsdk\b|runtime|'
                r'programming|interrupt|\btsr\b',
     'note': 'Developer-facing services and runtime interfaces.'},
    {'id': 'installation',
     'title': 'Application-specific installation procedures',
     'query': '(install OR installation OR DMSETUP OR SETUP OR "hard disk" '
              'OR "subdirectory")',
     'require': r'install|dmsetup|setup',
     'note': 'Installation sequences that constrain emulator and distribution setup.'},
    {'id': 'printing-graphics-fonts',
     'title': 'Printing, graphics, fonts and resources',
     'query': '("printer driver" OR "print driver" OR font OR fonts OR graphics '
              'OR "screen driver" OR resource OR "RES file" OR printer)',
     'require': r'printer|font|graphic|driver|\bres\b|resource',
     'note': 'Printer drivers, fonts and resource files relevant to rendering research.'},
    {'id': 'version-incompatibilities',
     'title': 'Version-specific incompatibilities',
     'query': '(incompatible OR "not compatible" OR "does not work" OR "will not work" '
              'OR "version 2" OR "version 3" OR upgrade)',
     'require': r'incompatib|not compatible|does not work|will not work|'
                r'version [23]|upgrad',
     'note': 'Version boundaries stated by a document, not confirmed by a native test.'},
    {'id': 'telecommunications-and-pclink',
     'title': 'Telecommunications and PC-Link',
     'query': '("PC-Link" OR "PC Link" OR PCLINK OR modem OR telecommunications '
              'OR FaxMate OR "phone number" OR communications)',
     'require': r'pc.?link|modem|telecommunication|faxmate|communications|phone',
     'note': 'Modem, PC-Link and FaxMate workflows.'},
)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def search_topic(db, query, row_limit):
    return db.execute(
        """SELECT t.document_id, t.number, t.page_number, t.title, t.source,
                  d.source_url, d.format, t.body
           FROM page_text AS t JOIN document AS d ON d.id=t.document_id
           WHERE page_text MATCH ? ORDER BY rank, t.number, t.page_number
           LIMIT ?""",
        (query, row_limit)).fetchall()


def lead_for(document_id, rows):
    """Locator lead whose verification status is the weakest included page.

    A topic can match a reviewed page and an unreviewed OCR page of the same
    document. Reporting only the strongest class would let the reviewed page
    vouch for text nobody checked, so every page keeps its own class and the
    lead requires verification whenever any matched page does.
    """
    evidence = sorted({row[4] for row in rows if row[4] in EVIDENCE_RANK},
                      key=lambda value: EVIDENCE_RANK[value])
    best = evidence[0] if evidence else 'none'
    pages = sorted({row[2] for row in rows})
    page_evidence = {}
    for row in rows:
        if row[4] not in EVIDENCE_RANK:
            continue
        current = page_evidence.get(row[2])
        if current is None or EVIDENCE_RANK[row[4]] < EVIDENCE_RANK[current]:
            page_evidence[row[2]] = row[4]
    requires = sorted(page for page, kind in page_evidence.items()
                      if kind != 'reviewed-correction')
    mixed = len(evidence) > 1
    return {
        'number': rows[0][1],
        'document_id': document_id,
        'title': rows[0][3],
        'format': rows[0][6],
        'source_url': rows[0][5],
        'pages': pages[:5],
        'more_pages': max(0, len(pages) - 5),
        'hits': len(rows),
        'evidence': best,
        'evidence_classes': evidence,
        'verification': 'mixed-requires-page-verification' if mixed
                        else VERIFICATION.get(best, 'none'),
        'verification_required': bool(requires),
        'pages_requiring_verification': requires[:5],
        'more_pages_requiring_verification': max(0, len(requires) - 5),
    }


def topic_leads(db, topic, document_limit, row_limit):
    rows = search_topic(db, topic['query'], row_limit)
    required = re.compile(topic['require'], re.I)
    grouped = {}
    for row in rows:
        if row[4] == 'none' or not required.search(row[7] or ''):
            continue
        grouped.setdefault(row[0], []).append(row)
    leads = [lead_for(document_id, grouped[document_id])
             for document_id in grouped][:document_limit]
    return {
        'id': topic['id'],
        'title': topic['title'],
        'query': topic['query'],
        'require': topic['require'],
        'note': topic['note'],
        'hit_rows': len(rows),
        'documents': len(grouped),
        'returned': len(leads),
        'leads': leads,
    }


def build(db, document_limit=120, row_limit=None):
    """Return the public lead index: locators and evidence class, never document text."""
    row_limit = row_limit or document_limit * 8
    counts = {
        'documents': db.execute('SELECT count(*) FROM document').fetchone()[0],
        'pages': db.execute('SELECT count(*) FROM page').fetchone()[0],
        'indexed_pages': db.execute('SELECT count(*) FROM page_text').fetchone()[0],
        'reviewed_pages': db.execute(
            "SELECT count(*) FROM page_text WHERE source='reviewed-correction'"
        ).fetchone()[0],
    }
    return {
        'schema_version': SCHEMA_VERSION,
        'generated_utc': utc(),
        'catalog_counts': counts,
        'limits': {'documents_per_topic': document_limit, 'rows_per_query': row_limit},
        'evidence_order': list(EVIDENCE_RANK),
        'caution': 'A lead is a place to look, not a technical claim. Leads whose '
                   'evidence is unreviewed OCR must be checked against the original '
                   'page before any identifier, version or procedure is repeated as fact.',
        'topics': [topic_leads(db, topic, document_limit, row_limit) for topic in TOPICS],
    }


def query(index, term, limit=40):
    """Search the built index by topic, title or document number."""
    needle = term.casefold()
    hits = []
    for topic in index['topics']:
        for lead in topic['leads']:
            fields = (topic['title'], lead['title'] or '',
                      f'{lead["number"]:05d}', str(lead['number']))
            if any(needle in field.casefold() for field in fields):
                hits.append((topic['id'], lead))
    for topic_id, lead in hits[:limit]:
        print(f'{lead["number"]:05d} {topic_id:<34} {lead["evidence"]:<18} '
              f'p{",".join(str(page) for page in lead["pages"])} '
              f'{(lead["title"] or "")[:52]}')
    print(f'{len(hits)} lead(s) matched {term!r} in {len(hits[:limit])} shown')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    build_parser = commands.add_parser('build')
    build_parser.add_argument('catalog', type=Path)
    build_parser.add_argument('--output', type=Path, required=True)
    build_parser.add_argument('--documents', type=int, default=120)
    build_parser.add_argument('--rows', type=int)
    query_parser = commands.add_parser('query')
    query_parser.add_argument('index', type=Path)
    query_parser.add_argument('term')
    query_parser.add_argument('--limit', type=int, default=40)
    args = parser.parse_args()
    if args.command == 'build':
        with closing(sqlite3.connect(f'{args.catalog.resolve().as_uri()}?mode=ro',
                                     uri=True)) as db:
            index = build(db, args.documents, args.rows)
        args.output.write_text(json.dumps(index, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'topics': [{'id': topic['id'], 'documents': topic['documents'],
                                      'returned': topic['returned']}
                                     for topic in index['topics']],
                          'catalog_counts': index['catalog_counts']}, indent=2))
    else:
        query(json.loads(args.index.read_text(encoding='utf-8')), args.term, args.limit)


if __name__ == '__main__':
    main()
