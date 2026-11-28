# SPDX-FileCopyrightText: 2026 Michael A. Hall
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare local OCR profiles and check critical identifiers on scanned pages.

This measures agreement between saved profiles and whether known document and
catalog numbers survive recognition. Agreement is evidence about stability, not
proof of correctness; reviewed publication still needs inspection of the page.
"""

import argparse
import json
import re
import sqlite3
from contextlib import closing
from difflib import SequenceMatcher

CATALOG = re.compile(r'\b\d{1,3}\s*[-–]\s*\d{3,4}[A-Za-z]?\b')
FILENAME = re.compile(r'\b[A-Za-z0-9_.-]{1,24}\.(?:EXE|PDM|RES|TXT|COM|BAT|HLP|ACC|DIC|WID)\b',
                      re.I)
VERSION = re.compile(r'\b\d+\.\d{2,3}(?:\.\d{1,3})?\b')
DOCUMENT = re.compile(r'\b\d{4,5}\b')


def catalog_key(value):
    match = re.fullmatch(r'(\d{1,3})\s*[-–]\s*(\d{3,4})([A-Za-z]?)', value.strip())
    return (int(match[1]), int(match[2]), match[3].upper()) if match else None


def identify(text, number, catalogs):
    compact = re.sub(r'\s+', ' ', text)
    numbers = DOCUMENT.findall(compact)
    found = {value for value in numbers if int(value) == number}
    exact = f'{number:05d}' in found
    catalogs_found = {value.replace(' ', '').replace('–', '-') for value in CATALOG.findall(compact)}
    expected = {value for value in catalogs if catalog_key(value)}
    matches = {value for value in catalogs_found if catalog_key(value) in
               {catalog_key(item) for item in expected}}
    return {
        'document_number_exact': exact,
        'document_number_unpadded': str(number) in found,
        'catalog_expected': sorted(expected),
        'catalog_matched': sorted(matches),
        'filenames': sorted({value.upper() for value in FILENAME.findall(compact)}),
        'version_strings': sorted(set(VERSION.findall(compact))),
    }


def load(db, numbers, profiles):
    query = """
        SELECT d.number, d.catalog_numbers, o.page_number, o.profile, o.normalized_text
        FROM ocr_page AS o JOIN document AS d ON d.id=o.document_id
    """
    parameters = []
    filters = []
    if numbers:
        filters.append('d.number IN (%s)' % ','.join('?' for _ in numbers))
        parameters.extend(numbers)
    if profiles:
        filters.append('o.profile IN (%s)' % ','.join('?' for _ in profiles))
        parameters.extend(profiles)
    if filters:
        query += ' WHERE ' + ' AND '.join(filters)
    query += ' ORDER BY d.number, o.page_number, o.profile'
    rows = {}
    with closing(sqlite3.connect(db)) as source:
        for number, catalogs, page, profile, text in source.execute(query, parameters):
            rows.setdefault((number, page), {})[profile] = text
    return rows


def compare(db, numbers, profiles):
    rows = load(db, numbers, profiles)
    with closing(sqlite3.connect(db)) as source:
        catalogs_by_number = {number: json.loads(value) for number, value in source.execute(
            'SELECT number, catalog_numbers FROM document')}
    report = {'pages': len(rows), 'profiles': sorted(profiles), 'identifier_checks': [],
              'profile_pairs': {}}
    for (number, page), texts in sorted(rows.items()):
        catalogs = catalogs_by_number.get(number, [])
        for profile, text in sorted(texts.items()):
            evidence = identify(text, number, catalogs)
            evidence.update({'number': number, 'page': page, 'profile': profile,
                             'characters': len(text.strip())})
            report['identifier_checks'].append(evidence)
        names = sorted(texts)
        for left in range(len(names)):
            for right in range(left + 1, len(names)):
                pair = names[left] + ' vs ' + names[right]
                ratio = SequenceMatcher(None, texts[names[left]], texts[names[right]]).ratio()
                bucket = report['profile_pairs'].setdefault(
                    pair, {'pages': 0, 'mean_similarity': 0.0})
                bucket['pages'] += 1
                bucket['mean_similarity'] += ratio
    for bucket in report['profile_pairs'].values():
        if bucket['pages']:
            bucket['mean_similarity'] = round(bucket['mean_similarity'] / bucket['pages'], 4)
            bucket['mean_distance'] = round(1 - bucket['mean_similarity'], 4)
    checks = report['identifier_checks']
    report['summary'] = {
        'pages': len(rows),
        'identifier_rows': len(checks),
        'document_exact': sum(row['document_number_exact'] for row in checks),
        'document_unpadded_only': sum(row['document_number_unpadded'] and
                                      not row['document_number_exact'] for row in checks),
        'catalog_pages_with_expected': sum(bool(row['catalog_expected']) for row in checks),
        'catalog_pages_matched': sum(bool(row['catalog_matched']) for row in checks),
        'filenames': sorted({value for row in checks for value in row['filenames']}),
        'version_strings': sorted({value for row in checks for value in row['version_strings']}),
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog')
    parser.add_argument('--numbers', type=int, nargs='*', default=[])
    parser.add_argument('--profiles', nargs='*', default=[])
    parser.add_argument('--output')
    args = parser.parse_args()
    report = json.dumps(compare(args.catalog, set(args.numbers), set(args.profiles)),
                        indent=2)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
