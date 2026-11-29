"""Turn private FR-01 trial receipts into one sanitized evidence document.

Inputs are the campaign's private receipts and stopped-image extracts. Only
hashes, sizes, byte ranges and structural facts are emitted: no machine paths,
screenshots, guest text or private locators. Re-running over the same receipts
produces the same document.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

PAGE = 1024
GROUP = 246
HEADER = 40

OPERATIONS = {
    'g10-f04': 'Reopen F04, read the visible record, exit without an edit',
    'g10-f07': 'Reopen F07, read the visible record, exit without an edit',
    'g11-preclose': 'Grow the first physical row, copy the image while the form is open, then close',
    'three-row': 'Add a third record to F02',
    'g15-middle-grow': 'Grow the middle index record (physically last) by four bytes',
    'g15b-middle-physical': 'Grow the middle physical row (first in index order) by four bytes',
    'g16-middle-delete': 'Delete the middle index record (physically last)',
    'g16b-middle-physical': 'Delete the middle physical row (first in index order)',
    'g18-reuse-equal': 'Delete the physically last row, then insert an equal-length row',
    'g19-reuse-longer': 'Delete the physically last row, then insert a longer row',
    'g18b-reuse-middle': 'Delete the middle physical row, then insert an equal-length row',
    'g19b-reuse-longer': 'Delete the middle physical row, then insert a row forty bytes longer',
    'g12-sort-serviced': 'Sort with an empty key list after Clear',
    'g12-serviced-applied': 'Sort with Serviced by as the sole key',
    'g17-growth': 'Insert 172 short records into a three-row clone',
    'g21-acceptance': 'Copy a tool-generated one-record file in, then open, Count and save it natively',
    'sort-base': 'Add a third record whose Serviced by value sorts ahead of both',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def data_table(data):
    """Directory descriptors as token lists, without judging acceptability."""
    cursor, out = PAGE, {}
    while cursor < 2 * PAGE and data[cursor] != 3:
        end = data.find(b'\x01\x02', cursor, 2 * PAGE)
        if end < 0:
            break
        tokens = [token.decode('ascii', 'replace') for token in data[cursor:end].split(b'\x01')]
        if len(tokens) > 1:
            out[tokens[1]] = tokens
        cursor = end + 2
    return out, cursor


def index_entries(data, page):
    entries = []
    for group in range(4):
        base = page * PAGE + HEADER + GROUP * group
        for slot in range(41):
            target, offset, ident = struct.unpack_from('<HHH', data, base + 6 * slot)
            if (target, offset, ident) == (0, 0, 0):
                break
            entries.append({'id': ident, 'page': target, 'offset': offset})
    return entries


def rows(data, first_page):
    from deskmate_formats import database
    page, cursor, out = first_page, first_page * PAGE, []
    pages = [first_page]
    while True:
        if data[cursor] == 0x80:
            end = data.index(b'\x01\x02', cursor) + 2
            out.append({'offset': cursor, 'length': end - cursor,
                        'id': data[cursor + 1],
                        'fields': [f.decode('ascii', 'replace')
                                   for f in data[cursor + 2:end - 2].split(b'\x01')]})
            cursor = end
            continue
        here = cursor // PAGE
        link = database.page_link(data, here)
        if not 2 <= link < len(data) // PAGE:
            break
        pages.append(link)
        cursor = link * PAGE
    return pages, out


def describe(path):
    data = path.read_bytes()
    tables, marker = data_table(data)
    result = {'sha256': sha(data), 'size': len(data),
              'directory_marker_offset': marker,
              'directory_tail_zero': not any(data[marker + 1:2 * PAGE]),
              'data_descriptor': tables.get('DATA')}
    tokens = tables.get('DATA')
    if tokens and len(tokens) >= 8:
        first_page, index_page = int(tokens[2]), int(tokens[7])
        pages, live = rows(data, first_page)
        from deskmate_formats import database
        index_pages, entries = [index_page], []
        while True:
            entries.extend(index_entries(data, index_pages[-1]))
            link = database.page_link(data, index_pages[-1])
            if not 2 <= link < len(data) // PAGE:
                break
            index_pages.append(link)
        result.update({'data_pages': pages, 'record_count_from_directory': int(tokens[4]),
                       'next_id_token': int(tokens[6]),
                       'index_page': index_page, 'index_pages': index_pages,
                       'index_entries': entries,
                       'row_count': len(live), 'rows': live})
    return result


def published(root=Path('.')):
    """List the specimens and site figures this campaign publishes."""
    manifest = json.loads((root / 'tests/fixtures/example-derived/manifest.json')
                          .read_text(encoding='utf-8'))
    fixtures = [{'path': 'tests/fixtures/example-derived/' + entry['path'],
                 'size': entry['size'], 'sha256': entry['sha256']}
                for entry in manifest['fixtures']]
    images = json.loads((root / 'website/reference-images.json').read_text(encoding='utf-8'))
    figures = [{'id': image['id'], 'path': 'website/src/assets/reference/' + image['path'],
                'sha256': image['sha256']}
               for image in images['images']
               if image.get('page_id') == 'research.filer-lifecycle']
    previous_fixtures = [
        'tests/fixtures/application-generated/filer/qrecord-tool-m9k2-20261129.fil']
    previous_figures = [
        'website/src/assets/reference/format-fr01/ui.filer.count-tool-file.png']
    return {'rights_basis': manifest['rights_basis'],
            'authorization': manifest['authorization'],
            'counts': {'fixtures_new': len(fixtures),
                       'fixtures_total': len(fixtures) + len(previous_fixtures),
                       'figures_new': len(figures) - len(previous_figures),
                       'figures_total': len(figures)},
            'previously_published': {'fixtures': previous_fixtures,
                                     'figures': previous_figures},
            'fixtures': fixtures, 'figures': figures}


def build(receipts, extracts, out_path):
    trials = []
    for name, operation in OPERATIONS.items():
        receipt_path = receipts / f'{name}.json'
        if not receipt_path.exists():
            continue
        receipt = json.loads(receipt_path.read_text())
        file_name = 'DESKMATE/QRECORD.FIL' if name == 'g21-acceptance' else 'DESKMATE/CARMAINT.FIL'
        trial = {'trial': name, 'parent': receipt['parent'], 'operation': operation,
                 'stopped': receipt['stopped'],
                 'disk_before_sha256': receipt['disk']['before_sha256'],
                 'disk_after_sha256': receipt['disk']['after_sha256'],
                 'changed_files': receipt['database']['changed'],
                 'database': file_name}
        detail = receipt['database']['details'].get(file_name)
        if detail:
            trial['database_changed_ranges'] = detail['changed_ranges']
            trial['database_size_before'] = detail['before_size']
            trial['database_size_after'] = detail['after_size']
        snapshot = next((shot for shot in receipt['replay']['shots'] if 'snapshot' in shot), None)
        if snapshot:
            trial['preclose_snapshot_sha256'] = snapshot['sha256']
            trial['preclose_matches_parent'] = snapshot['sha256'] == receipt['disk']['before_sha256']
        if receipt.get('candidate_sha256'):
            trial['candidate_sha256'] = receipt['candidate_sha256']
        extract = extracts / name / file_name.replace('/', '/')
        if extract.exists():
            trial['structure'] = describe(extract)
            if name == 'g21-acceptance':
                trial['native_saved_equals_candidate'] = \
                    trial['structure']['sha256'] == receipt['candidate_sha256']
        trials.append(trial)
    document = {
        'campaign': 'format-FR01-filer-lifecycle',
        'date': '2026-11-29',
        'application': 'DeskMate 3.05.00 Filer / Form Setup',
        'machine': 'Tandy 1000 RSX, i386SX 25 MHz, 4096 KiB, 86Box automation build, seed 1',
        'transport': 'authenticated loopback automation socket, headless launch, held at 0 ms',
        'evidence_limits': [
            'The published CARMAINT specimens are the only example-derived files in publication; guest disks and unreviewed captures remain private.',
            'The only natively accepted writer result is the empty-to-one QRECORD file; appends to a nonempty table are structural extrapolation.',
            'Record IDs above 255, a second DATA index page for writing and a second numeric schema remain unmeasured.',
        ],
        'published': published(),
        'trials': trials,
    }
    out_path.write_text(json.dumps(document, indent=1), encoding='utf-8', newline='\n')
    return document


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipts', type=Path, default=Path('local-results/fr01/receipts'))
    parser.add_argument('--extracts', type=Path, default=Path('local-results/fr01/extracts'))
    parser.add_argument('--out', type=Path,
                        default=Path('docs/evidence/fr01-filer-lifecycle-20261129.json'))
    args = parser.parse_args(argv)
    document = build(args.receipts, args.extracts, args.out)
    print(json.dumps({'trials': len(document['trials']), 'out': str(args.out)}, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
