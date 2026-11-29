"""Pilot a representative extraction for a deferred historical collection.

The pilot measures what text a collection already carries: embedded PDF text
coverage for catalog scans, and article headings for captured CompuServe
article files. It never recognizes images, never writes into the source tree
and never copies article bodies into its report.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

SCHEMA_VERSION = 1
MIN_PAGE_CHARS = 20
ARTICLE_HEADER = re.compile(r'^Display article\s+Subject:\s*(?P<subject>.+?)\s*$', re.M)
ARTICLE_DATE = re.compile(r'^\s*(?P<date>\d{2}/\d{2}/\d{2})\s+(?P<time>\d{2}:\d{2}:\d{2})\s*$', re.M)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def pdf_coverage(data):
    """Measure the embedded text layer; an unavailable library is reported, not guessed."""
    try:
        import pymupdf
    except ImportError:
        return {'pages': None, 'pages_with_text': None, 'characters': None,
                'unavailable': True}
    document = pymupdf.open(stream=memoryview(data), filetype='pdf')
    try:
        pages = []
        for index, page in enumerate(document, start=1):
            text = (page.get_text('text') or '').strip()
            pages.append({'page': index, 'chars': len(text),
                          'has_text': len(text) >= MIN_PAGE_CHARS})
    finally:
        document.close()
    return {
        'pages': len(pages),
        'pages_with_text': sum(1 for page in pages if page['has_text']),
        'characters': sum(page['chars'] for page in pages),
        'page_coverage': pages,
    }


def article_heading(text):
    header = ARTICLE_HEADER.search(text)
    if not header:
        return None
    date = ARTICLE_DATE.search(text, header.end())
    return {
        'subject': ' '.join(header.group('subject').split()),
        'captured': f'{date.group("date")} {date.group("time")}' if date else None,
    }


def pilot(root, manifest, collection_ids=None):
    results = []
    for entry in manifest['collections']:
        if collection_ids and entry['id'] not in collection_ids:
            continue
        files = []
        for relative in entry['paths']:
            path = Path(root) / relative
            record = {'path': relative}
            if path.suffix.lower() != '.zip':
                record['container'] = 'plain-file'
                files.append(record)
                continue
            record['container'] = 'zip'
            pdfs, articles = [], []
            with zipfile.ZipFile(path) as archive:
                for info in archive.infolist():
                    if info.is_dir():
                        continue
                    suffix = PurePosixPath(info.filename).suffix.lower()
                    if suffix == '.pdf':
                        coverage = pdf_coverage(archive.read(info))
                        pdfs.append({'member': info.filename,
                                     'pages': coverage['pages'],
                                     'pages_with_text': coverage['pages_with_text'],
                                     'characters': coverage['characters'],
                                     'unavailable': coverage.get('unavailable', False)})
                    elif suffix in ('.txt', '.doc', '.asc'):
                        heading = article_heading(
                            archive.read(info).decode('cp437', errors='replace'))
                        if heading:
                            articles.append({'member': info.filename, **heading})
            if pdfs:
                record['pdfs'] = pdfs
            if articles:
                record['articles'] = len(articles)
                record['article_samples'] = articles[:5]
                dates = sorted(article['captured'] for article in articles
                               if article['captured'])
                if dates:
                    record['capture_range'] = [dates[0], dates[-1]]
            files.append(record)
        results.append({'id': entry['id'], 'kind': entry['kind'], 'files': files})
    return {
        'schema_version': SCHEMA_VERSION,
        'generated_utc': utc(),
        'mode': 'measurement-only',
        'caution': 'Counts describe text already present in the files. They do not '
                   'establish that any text was reviewed, or that a page without an '
                   'embedded text layer has no readable content.',
        'collections': results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--collection', action='append', default=[])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    report = pilot(args.root, manifest, set(args.collection) or None)
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(text + '\n', encoding='utf-8')
    summary = [{'id': collection['id'],
                'pdfs': sum(len(file.get('pdfs', [])) for file in collection['files']),
                'articles': sum(file.get('articles', 0) for file in collection['files'])}
               for collection in report['collections']]
    print(json.dumps({'collections': summary}, indent=2))


if __name__ == '__main__':
    main()
